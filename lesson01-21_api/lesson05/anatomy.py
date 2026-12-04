"""
temperature 和 top测试
"""
import os                                  # 读环境变量
from dotenv import load_dotenv             # 加载 .env 的老朋友
from openai import OpenAI                  # 通用兼容协议客户端

load_dotenv()                              # 从 lesson05/.env 加载 Key
api_key = os.getenv("DEEPSEEK_API_KEY")    # 取出 Key
print("Key 前 6 位：", api_key[:6] + "***") # 老规矩：只露前 6 位

client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")  # 同一家门口，同一把套路

question = "给一个把秒数格式化成'几分几秒'的函数起三个好名字, 直接列出名字, 不要解释"

def ask_once(question, temperature ):
    """
    在指定温度下发一次请求, 只返回回答正文
    """
    resp = client.chat.completions.create(
        model="deepseek-flash",
        messages=[{"role": "user", "content": question}],
        temperature=temperature
    )
    return resp.choices[0].message.content

# print("单词试发", ask_once(question, 0.7))

def experiment(question, temperature, rounds=5):
    """同一问题、同一温度连打 rounds 次，打印每次答案和发散度"""
    print("=" * 46)
    print(f"temperature={temperature}，同一问题连打 {rounds} 次：")
    answers = []
    for i in range(1, rounds + 1):
        one_line = " / ".join(ask_once(question, temperature).split())  # 换行压成一行，好对比
        answers.append(one_line)
        print(f"  第{i}次：{one_line}")
    print(f"  → {rounds} 次里出现了 {len(set(answers))} 种不同回答")     # set 去重数一数发散度
    print()

experiment(question, temperature=0)        # 第一组：冰点——看它稳不稳
experiment(question, temperature=0.7)
experiment(question, temperature=1.3)