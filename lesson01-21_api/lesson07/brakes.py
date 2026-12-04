"""
finish_reason
"""

import os                                  # 读环境变量
from dotenv import load_dotenv             # 加载 .env 的老朋友
from openai import OpenAI                  # 通用兼容协议客户端

load_dotenv()                              # 从 lesson07/.env 加载 Key
api_key = os.getenv("DEEPSEEK_API_KEY")    # 取出 Key
print("Key 前 6 位：", api_key[:6] + "***") # 老规矩：只露前 6 位

client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")  # 同一家门口，同一把套路

def safe_complete(messages, max_tokens=800, max_rounds=3):
    """带自动续写的调用：length 接着写、content_filter 给兜底、其余原样返回"""
    msgs = list(messages)                   # 复制一份剧本，别弄脏调用方的原件
    text = ""
    for round_i in range(1, max_rounds + 1):
        resp = client.chat.completions.create(
            model="deepseek-flash",
            messages=msgs,
            max_tokens=max_tokens,
        )
        choice = resp.choices[0]
        piece = choice.message.content or ""   # content_filter 时 content 可能为 None，防一手
        text += piece
        reason = choice.finish_reason
        print(f"  第{round_i}轮：finish_reason={reason}，本轮 {len(piece)} 字")
        if reason == "stop":                # 自然说完——完整交付，收工
            return text
        if reason == "content_filter":      # 被安全拦截——已拼接的内容不能用，给兜底话术
            return "抱歉，这个话题我暂时无法回答，请换个问法试试。"
        if reason != "length":              # 认识的都处理了，剩下的是罕见值——标记后返回
            return f"[未处理的 finish_reason: {reason}]"
        msgs.append({"role": "assistant", "content": piece})  # 续写的关键：把半截稿续进剧本
    return text + "……（续写轮次用尽仍未写完，请调大 max_tokens 再试）"

print("实验 1: max_token=500 强制截断, 看 safe_complete 自动续写")
essay = safe_complete(
    messages=[{ "role": "user", "content": "写一段介绍西湖的短文, 分成三段, 每段写两三句话" }],
    max_tokens=500
)
print(f"-- 拼接后共 {len(essay)} 字 --")
print(essay)

# print("实验 2: 正常问题触发 stop, 一轮收工")
# answer = safe_complete(
#     messages=[{"role": "user", "content": "用一句话介绍python"}]
# )
# print(answer)