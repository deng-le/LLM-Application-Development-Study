"""
register_model 多模型路由注册 测试
"""

import os
from dotenv import load_dotenv

load_dotenv()

from llmkit import LLMClient

client = LLMClient()

client.register_model(                      # 接入点一：DeepSeek 默认端点（不传端点/钥匙，自动用默认）
    "ds-flash", "deepseek-flash",
)
client.register_model(                      # 接入点二：百炼 Qwen——OpenAI 兼容端点（第 01 课账号准备的兑现）
    "qwen", "qwen3.8-flash",
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    api_key=os.getenv("DASHSCOPE_API_KEY", ""),
    prices={"input": 0.8, "output": 2.0, "cache_hit": 0.2},   # 元/百万 token，教学示例价
)

print("注册表：")
for alias, prof in client.registry.items():
    print(f"  {alias:<10} → {prof['model']:<16} @ {prof['base_url']}")

Q = [{"role": "user", "content": "用一句话说明你是哪家公司的模型"}]
for alias in ("ds-flash", "qwen"):
    print(f"\n—— model_alias={alias} ——")
    r = client.chat(Q, scene="whoami", model_alias=alias, max_tokens=800)
    print("  ", r.content)
    print(f"   实际服务模型：{r.model} ｜ 费用 {r.cost:.6f} 元 ｜ 耗时 {r.secs:.1f}s")