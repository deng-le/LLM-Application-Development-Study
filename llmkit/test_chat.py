"""
chat方法测试
"""
from llmkit import LLMClient

client = LLMClient()
print("工具开始")
r = client.chat(
    [{"role": "user", "content": "用一句话介绍你自己"}],
    scene="great", preset="fast", max_tokens=800,
)
print("  回执：", r)
print("  正文：", r.content)
print(f"  记账：{len(client.records)} 条流水已入账，本次费用 {r.cost:.6f} 元")