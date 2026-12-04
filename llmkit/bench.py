"""
轻量压测：20 并发 × 10 条请求，
观察限流重试表现
"""

from concurrent.futures import ThreadPoolExecutor   # 压测
from time import perf_counter

from llmkit import LLMClient

client = LLMClient()


def one_task(i):
    """一条压测请求：只回一个数字，把输出压到最短——考察的是链路，不是模型"""
    r = client.chat([{"role": "user", "content": f"只回复数字 {i}，不要任何其他内容"}],
                    scene="bench", preset="fast", max_tokens=800)
    return r.content.strip(), r.secs


t0 = perf_counter()
with ThreadPoolExecutor(max_workers=20) as pool:     # 20 个工人，10 件活——并发全开
    results = list(pool.map(one_task, range(10)))
wall = perf_counter() - t0

ok = sum(1 for c, _ in results if c)                 # 有正文就算成功（429 重试由装甲兜底）
secs = [s for _, s in results]
print(f"压测完成：{ok}/10 成功 ｜ 墙钟 {wall:.1f}s ｜ 最快 {min(secs):.1f}s ｜ 最慢 {max(secs):.1f}s")
print(f"引擎池：{len(client._engines)} 个引擎 ｜ 重试全程由装甲自动处理（若有，输出里能看到退避行）")

print("\n—— 能力档案原料：bench 场景报表 ——")
print(client.get_usage_report(scene="bench"))

client.close()                                       # 谁开门谁锁门——压测完释放连接
print("\n连接已释放，压测结束。")