"""
错误处理层: 代码模拟各项错误
"""
import os                                  # 读环境变量（本课主脚本其实用不到 Key——纯函数库）
import time                                # 退避计时
import random                              # 抖动
import json                                # 结构化日志的载体
from datetime import datetime              # 日志时间戳
from dotenv import load_dotenv             # 加载 .env 的老朋友
from openai import (                       # 七个异常类：分类器的原料
    APIStatusError,                        # 带状态码的基类（400/402/5xx…走它）
    AuthenticationError,                   # 401
    PermissionDeniedError,                 # 403
    RateLimitError,                        # 429
    InternalServerError,                   # 5xx
    APIConnectionError,                    # 网络（APITimeoutError 是它的子类）
    APITimeoutError,                       # 超时
)

def classify_error(exc):
    """错误分类器：把任何异常分进三格——可重试 / 不可重试 / 需人工介入"""
    if isinstance(exc, (RateLimitError, APIConnectionError, InternalServerError)):
        return "retryable"                  # 时间问题：等一等再试（超时是 APIConnectionError 子类，自动入围）
    if isinstance(exc, AuthenticationError):
        return "fatal"                      # 401：Key 坏了，重试无意义
    if isinstance(exc, PermissionDeniedError):
        return "manual"                     # 403：得人工开权限 / 查账户
    if isinstance(exc, APIStatusError):
        return "retryable" if exc.status_code >= 500 else "fatal"  # 其余按状态码一刀切
    return "manual"                         # 不认识的一律人工看，别自作主张

def log_call(event, exc=None, summary=""):
    """结构化日志：往 err_log.jsonl 追加一行 JSON"""
    record = {
        "time": datetime.now().isoformat(timespec="seconds"),   # 要素一：时间
        "event": event,                     # attempt_failed / success / giveup
        "summary": summary,                 # 要素二：请求摘要
    }
    if exc is not None:
        record["error"] = type(exc).__name__
        record["status_code"] = getattr(exc, "status_code", None)   # 要素三：状态码
        record["request_id"] = getattr(exc, "request_id", None)     # 要素四：追踪号
    with open("err_log.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def call_with_retry(func, *args, max_retries=3, base_delay=0.5, summary="", **kwargs):
    """四件套合体：错误分类 → 指数退避 → 预算上限 → 全程日志"""
    for attempt in range(1, max_retries + 2):
        try:
            result = func(*args, **kwargs)
            log_call("success", summary=summary)
            return result
        except Exception as e:              # 先统一接住，交给分类器裁决
            log_call("attempt_failed", exc=e, summary=summary)
            kind = classify_error(e)
            if kind != "retryable" or attempt > max_retries:
                log_call("giveup", exc=e, summary=summary)
                raise                       # 不可重试 / 预算花光：认输，原样上抛
            wait = base_delay * 2 ** (attempt - 1) + random.uniform(0, 0.1)
            print(f"  第{attempt} 次失败（{type(e).__name__}→{kind}），退避 {wait:.1f}s")
            time.sleep(wait)


def _like(parent, message="mock"):
    """造'长得像'某 SDK 异常的假异常类：继承真实类（isinstance 照样匹配），构造极简"""
    class _E(parent):
        def __init__(self):
            Exception.__init__(self, message)
    _E.__name__ = parent.__name__          # 报错时显示真实类名，日志更好读
    return _E

def _flaky(n_fail, exc_cls):
    """造'前 n_fail 次抛错、之后成功'的假函数——mock 的本质：按剧本犯错"""
    state = {"calls": 0}

    def fake():
        state["calls"] += 1
        if state["calls"] <= n_fail:
            raise exc_cls()
        return "ok"
    return fake, state

# def test_retryable_then_success():
#     """429 属于可重试：前两次失败，第三次成功，最终拿到 ok"""
#     fake, state = _flaky(2, _like(RateLimitError, "Error code: 429"))
#     result = call_with_retry(fake, max_retries=3, base_delay=0.05, summary="t1·可重试")
#     assert result == "ok"
#     assert state["calls"] == 3              # 失败 2 次 + 成功 1 次
#
# test_retryable_then_success()
# print("  PASS test_retryable_then_success")

# def test_fatal_no_retry():
#     """401 属于不可重试：立刻上抛，一次重试都不浪费"""
#     fake, state = _flaky(99, _like(AuthenticationError, "Error code: 401"))
#     try:
#         call_with_retry(fake, base_delay=0.05, summary="t2·不可重试")
#         raise AssertionError("401 应该直接上抛")
#     except AuthenticationError:
#         pass
#     assert state["calls"] == 1              # 只调了一次
#
# test_fatal_no_retry()
# print("  PASS test_fatal_no_retry")
#
# def test_classify_manual():
#     """403 和不认识的异常都归'需人工介入'"""
#     assert classify_error(_like(PermissionDeniedError, "403")()) == "manual"
#     assert classify_error(ValueError("不认识的错")) == "manual"
#
# test_classify_manual()
# print("  PASS test_classify_manual")

# def test_giveup_after_budget():
#     """预算耗尽：永远 500 的函数，重试 2 次后认输上抛"""
#     fake, state = _flaky(99, _like(InternalServerError, "Error code: 500"))
#     try:
#         call_with_retry(fake, max_retries=2, base_delay=0.05, summary="t4·预算耗尽")
#         raise AssertionError("预算耗尽应该上抛")
#     except InternalServerError:
#         pass
#     assert state["calls"] == 3              # 首发 + 2 次重试
#
# test_giveup_after_budget()
# print("  PASS test_giveup_after_budget")
#
# def test_log_jsonl():
#     """成功调用也记日志，且日志文件每行都是合法 JSON"""
#     fake, _ = _flaky(0, _like(RateLimitError))
#     call_with_retry(fake, summary="t5·日志")
#     lines = open("err_log.jsonl", encoding="utf-8").read().strip().splitlines()
#     assert lines
#     json.loads(lines[-1])                   # 最后一行能被解析成 JSON
#
# test_log_jsonl()
# print("  PASS test_log_jsonl")

