"""
count_token.py
token测试
"""

import os                                  # 读环境变量
from dotenv import load_dotenv             # 加载 .env 的老朋友
from openai import OpenAI                  # 通用兼容协议客户端

load_dotenv()                              # 从 lesson14/.env 加载 Key
api_key = os.getenv("DEEPSEEK_API_KEY")    # 取出 Key
print("Key 前 6 位：", api_key[:6] + "***") # 老规矩：只露前 6 位

client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")  # 同一家门口，同一把套路

def count_tokens(text):
    """
    用平台自己的分词器数token: 把文本当输入发出去, 读会账单中的 prompt_tokens
    """
    resp = client.chat.completions.create(
        model="deepseek-flash",
        messages=[{"role": "user", "content": text}],
        temperature=0,
        max_tokens=1,
    )
    return resp.usage.prompt_tokens

# print("单发验证: 今天天气不错", count_tokens("今天天气不错"), "token")

TEXTS = [                                  # 三组各 3 段：中文组、英文组（同内容对照）、工程混合组
    ("中文·短句", "今天天气不错。"),
    ("中文·段落", "西湖位于浙江省杭州市西面，三面环山，一面临城，是中国大陆首批国家重点风景名胜区。"),
    ("中文·长句", "在人工智能快速发展的今天，大语言模型已经成为软件开发领域不可或缺的基础设施。"),
    ("英文·短句", "The weather is nice today."),
    ("英文·段落", "West Lake is located in the west of Hangzhou, Zhejiang Province, surrounded by mountains on three sides."),
    ("英文·长句", "In the era of rapid AI development, large language models have become essential infrastructure for software engineering."),
    ("混合·中英", "把 status_code 和 request_id 记进 err_log.jsonl，方便后续用 pandas 聚合分析。"),
    ("混合·代码", "def count_tokens(text):\n    return len(text.split())"),
    ("混合·JSON", '{"name": "小明", "age": 25, "city": "杭州"}'),
]

print("\n——— 九段实测：字符数 / token 数 / 字符token比 ———")
for label, text in TEXTS:
    tokens = count_tokens(text)            # 每段一次调用：只花输入侧的钱
    print(f"{label:<10} 字符 {len(text):>4} ｜ token {tokens:>4} ｜ 字符/token {len(text) / tokens:>5.1f}")