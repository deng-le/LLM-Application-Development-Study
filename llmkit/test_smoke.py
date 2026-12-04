"""
冒验收入口
"""

from llmkit import LLMClient

client = LLMClient()

r = client.chat([{"role": "user", "content": "回复OK两个字母即可"}],
                scene="smoke", preset="fast", max_tokens=800)
assert r.content and r.finish_reason == "stop"

report = client.get_usage_report()
assert "smoke" in report

print("通过")
print("回复:", r.content[:40])
print(f"费用: {r.cost:.6f} 元 | 耗时 {r.secs:.1f}s")
print(report)