"""
错误处理三件套：classify_error / log_call / call_with_retry
"""

import json  # 日志一行一个 JSON
import random  # 退避抖动
import time  # 退避睡觉
from datetime import datetime  # 日志时间戳

from openai import (  # 七个异常类：分类器的原料
    APIStatusError,  # 带状态码的基类（400/402/5xx…走它）
    AuthenticationError,  # 401
    PermissionDeniedError,  # 403
    RateLimitError,  # 429
    InternalServerError,  # 5xx
    APIConnectionError,  # 网络（APITimeoutError 是它的子类）
    APITimeoutError,  # 超时
)


def classify_error(exc):
    """错误分类器：把任何异常分进三格——可重试 / 不可重试 / 需人工介入"""
    if isinstance(exc, (RateLimitError, APIConnectionError, InternalServerError)):
        return "retryable"  # 时间问题：等一等再试（超时是 APIConnectionError 子类，自动入围）
    if isinstance(exc, AuthenticationError):
        return "fatal"  # 401：Key 坏了，重试无意义
    if isinstance(exc, PermissionDeniedError):
        return "manual"  # 403：得人工开权限 / 查账户
    if isinstance(exc, APIStatusError):
        return "retryable" if exc.status_code >= 500 else "fatal"  # 其余按状态码一刀切
    return "manual"  # 不认识的一律人工看，别自作主张


def log_call(event, exc=None, summary=""):
    """结构化日志：往 err_log.jsonl 追加一行 JSON——第 10 课的四要素都在"""
    record = {
        "time": datetime.now().isoformat(timespec="seconds"),  # 要素一：时间
        "event": event,  # attempt_failed / success / giveup
        "summary": summary,  # 要素二：请求摘要
    }
    if exc is not None:
        record["error"] = type(exc).__name__
        record["status_code"] = getattr(exc, "status_code", None)  # 要素三：状态码
        record["request_id"] = getattr(exc, "request_id", None)  # 要素四：追踪号
    with open("err_log.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def call_with_retry(func, *args, max_retries=3, base_delay=0.5, summary="", **kwargs):
    """四件套合体：分类裁决 → 指数退避 → 预算上限 → 全程日志"""
    for attempt in range(1, max_retries + 2):
        try:
            result = func(*args, **kwargs)
            log_call("success", summary=summary)
            return result
        except Exception as e:  # 先统一接住，交给分类器裁决
            log_call("attempt_failed", exc=e, summary=summary)
            kind = classify_error(e)
            if kind != "retryable" or attempt > max_retries:
                log_call("giveup", exc=e, summary=summary)
                raise  # 不可重试 / 预算花光：认输，原样上抛
            wait = base_delay * 2 ** (attempt - 1) + random.uniform(0, 0.1)
            print(f"  第{attempt} 次失败（{type(e).__name__}→{kind}），退避 {wait:.1f}s")
            time.sleep(wait)