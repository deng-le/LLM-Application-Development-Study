"""
测试 轻量、推理、旗舰等不同模型
"""

import os                                  # 读环境变量
import time                                # 计时用：perf_counter 是高精度秒表
from dotenv import load_dotenv             # 加载 .env 的老朋友
from openai import OpenAI                  # 通用兼容协议客户端

load_dotenv()                              # 从 lesson08/.env 加载 Key
api_key = os.getenv("DEEPSEEK_API_KEY")    # 取出 Key
print("Key 前 6 位：", api_key[:6] + "***") # 老规矩：只露前 6 位

client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")  # 同一家门口，同一把套路

CASES = [                                  # 10 条可判分的抽取任务：(标准答案, 中文数字)
    (7, "七"), (12, "十二"), (40, "四十"), (105, "一百零五"), (236, "二百三十六"),
    (300, "三百"), (418, "四百一十八"), (560, "五百六十"), (709, "七百零九"), (999, "九百九十九"),
]

def run_benchmark(model_name, cases):
    """给一个模型跑全部用例，返回（正确数、总耗时、总 token、思考字数）"""
    correct = 0
    total_secs = 0.0
    total_tokens = 0
    think_chars = 0
    for num, cn in cases:
        t0 = time.perf_counter()           # 高精度秒表：掐这一条从发出到收回
        resp = client.chat.completions.create(
            model=model_name,
            messages=[{"role": "user", "content": f"把下面的中文数字转换成阿拉伯数字，只输出数字本身：{cn}"}],
            temperature=0,                 # 抽取任务用低温——第 05 课场景表的学以致用
        )
        total_secs += time.perf_counter() - t0
        answer = (resp.choices[0].message.content or "").strip()
        if answer == str(num):             # 答案唯一，机器判分
            correct += 1
        total_tokens += resp.usage.total_tokens
        think = getattr(resp.choices[0].message, "reasoning_content", None)  # 推理模型才有：思考过程
        if think:
            think_chars += len(think)
    return correct, total_secs, total_tokens, think_chars

# print("基准 1: deepseek-flash(轻量款)")
# c1, s1, t1, k1 = run_benchmark("deepseek-flash", CASES)
# print(f" 正确率: {c1}/10 ")
# print(f"  总耗时   ：{s1:.1f} 秒")
# print(f"  总 token ：{t1}")
# print(f"  思考字数 ：{k1}（普通模型不思考）")

print("基准 2: deepseek-v4-pro(推理款)")
c1, s1, t1, k1 = run_benchmark("deepseek-v4-pro", CASES)
print(f" 正确率: {c1}/10 ")
print(f"  总耗时   ：{s1:.1f} 秒")
print(f"  总 token ：{t1}")
print(f"  思考字数 ：{k1}（普通模型不思考）")