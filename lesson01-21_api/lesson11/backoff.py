"""
错误码 429：限流。
进行重试：
    指数退避：第一次失败1s，然后2s、4s...  最多15s
    抖动：增加随机量
    重试次数限制
"""

import os                                  # 读环境变量
import time                                # 退避计时用
import random                              # 抖动用：给退避时长加随机量
from concurrent.futures import ThreadPoolExecutor  # 标准库线程池：压测并发用
from dotenv import load_dotenv             # 加载 .env 的老朋友
from openai import OpenAI                  # 通用兼容协议客户端
from openai import RateLimitError, APIConnectionError, InternalServerError  # 可重试的三类异常

load_dotenv()                              # 从 lesson11/.env 加载 Key
api_key = os.getenv("DEEPSEEK_API_KEY")    # 取出 Key
print("Key 前 6 位：", api_key[:6] + "***") # 老规矩：只露前 6 位

client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")  # 同一家门口，同一把套路


"""
python装饰器写法
"""
def _get_retry_after(exc):
    """从异常里挖 retry-after 头：服务端说'至少等我 X 秒'（没有则 None）"""
    resp = getattr(exc, "response", None)
    raw = resp.headers.get("retry-after") if resp is not None else None
    return float(raw) if raw else None

def retry_with_backoff(max_retries=4, base_delay=1.0):
    """指数退避重试装饰器：只救 429/5xx/网络错误，其余原样抛出"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            for attempt in range(1, max_retries + 2):   # 第 1 次是首发，其后才是重试
                try:
                    return func(*args, **kwargs)
                except (RateLimitError, APIConnectionError, InternalServerError) as e:
                    if attempt > max_retries:           # 重试预算花光：认输，原样上抛
                        raise
                    wait = base_delay * 2 ** (attempt - 1)  # 指数退避：1 → 2 → 4 → 8 秒
                    ra = _get_retry_after(e)                # 服务端发过话，就以它为下限
                    if ra:
                        wait = max(wait, ra)
                    wait += random.uniform(0, wait * 0.3)   # 抖动：最多再加三成
                    print(f"    第{attempt} 次尝试失败（{type(e).__name__}），退避 {wait:.1f} 秒后重试……")
                    time.sleep(wait)
        return wrapper
    return decorator

@retry_with_backoff(max_retries=4, base_delay=1.0)
def ask(question):
    """被装饰的调用：失败自动按节奏重试，业务代码毫无感知"""
    resp = client.chat.completions.create(
        model="deepseek-flash",
        messages=[{"role": "user", "content": question}],
        temperature=0,
        max_tokens=200,
    )
    return resp.usage.total_tokens

print("单发验证：", ask("1+1 等于几？"), "token")


print("\n压测：20 个任务丢给 10 个线程同时跑，看装饰器把 429 救回来")
with ThreadPoolExecutor(max_workers=10) as pool:   # 10 个"工人"并发干活，模拟批量任务
    results = list(pool.map(ask, ["1+1 等于几？"] * 20))
print(f"20 次全部成功，共消耗 {sum(results)} token")