"""
从api key到第一句话
"""
import os  # 读环境变量要用到它
from dotenv import load_dotenv
# 通用的兼容写一客户端
from openai import OpenAI

load_dotenv()
api_key = os.getenv("DEEPSEEK_API_KEY")    # 按变量名把 Key 取出来

client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")

response = client.chat.completions.create(
    model="deepseek-flash",
    messages=[{ "role": "user", "content": "用一句话介绍你自己" }]
)

# 打印一条分割线, 让我们的输出更好看一些
print("=" * 40)
# 正文: 第一条候选回答的内容
print(response.choices[0].message.content)
# 账单: 这次对话一共花了多少钱
print("本次消耗的Token:", response.usage.total_tokens)