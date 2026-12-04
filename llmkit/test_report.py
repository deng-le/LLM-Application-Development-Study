"""
get_usage_report方法测试
20次混合调用
"""
import time
from llmkit import LLMClient

client = LLMClient()

tasks = [
    ("translate", "把这句话翻译成英文: 千里之行, 始于足下"),
    ("summary", "用一句话概括: Python 用缩进表达大妈快, 省了大括号, 但要求全队编辑器配置统一"),
    ("qa", "HTTP 404 是什么意思")
]

print("跑20次混合调用")
for i in range(20):
    scene, q = tasks[i % 3]
    client.chat([{"role": "user", "content": q}], scene=scene, preset="fast", max_tokens=800 )
    time.sleep(0.63)

print()
print(client.get_usage_report())

print("过滤示例")
print(client.get_usage_report(scene="translate"))