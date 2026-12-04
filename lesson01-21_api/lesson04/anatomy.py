"""
choices、usage、id等字段
"""

import os                                  # 读环境变量
from dotenv import load_dotenv             # 加载 .env 的老朋友
from openai import OpenAI                  # 通用兼容协议客户端
import json
from datetime import datetime

load_dotenv()                              # 从 lesson04/.env 加载 Key
api_key = os.getenv("DEEPSEEK_API_KEY")    # 取出 Key
print("Key 前 6 位：", api_key[:6] + "***") # 老规矩：只露前 6 位

client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")  # 同一家门口，同一把套路

response = client.chat.completions.create( # 今天的主角：response 对象
    model="deepseek-flash",
    messages=[{"role": "user", "content": "用一句话解释什么是 token"}],
)
# print(response)                            # 原始全貌——第 02 课见过，今天拆开逐个看

"""
对象摊开成json格式打印
"""
# data = response.model_dump()
# print(json.dumps(data, ensure_ascii=False, indent=2))
# print("created翻译成人话: ", datetime.fromtimestamp(response.created))

def pprint_response(resp):
    """响应解剖台：把关键字段逐行格式化打印"""
    print("=" * 46)
    print(f"id       : {resp.id}")                    # 本次调用的唯一编号（订单号）
    print(f"object   : {resp.object}")                # 对象类型：chat.completion
    print(f"model    : {resp.model}")                 # 实际服务你的模型（不一定是请求名）
    print(f"created  : {datetime.fromtimestamp(resp.created)}")  # 生成时间（已翻译）
    choice = resp.choices[0]                          # 候选列表永远取第 0 个
    print(f"finish_reason : {choice.finish_reason}")  # 模型为什么停下（第07课专讲）
    msg = choice.message
    print(f"role     : {msg.role}")                   # 回复者身份：assistant
    print(f"content  : {msg.content}")                # 回答正文（每天取一百遍的那个）
    print(f"refusal  : {msg.refusal}")                # 拒答说明：正常调用恒为 None
    print(f"annotations : {msg.annotations}")         # 标注信息：文本调用一般 None
    u = resp.usage
    print(f"usage.prompt_tokens     : {u.prompt_tokens}")      # 输入：你发过去的
    print(f"usage.completion_tokens : {u.completion_tokens}")  # 输出：模型写出来的
    print(f"usage.total_tokens      : {u.total_tokens}")       # 总量 = 输入 + 输出

pprint_response(response)                   # 先解剖刚才那一次调用

questions = [
    ("超短问题", "1+1等于几"),
    ("普通问题", "用三句话介绍成都"),
    ("长答问题", "详细介绍 TCP 三次握手的每一步, 越详细越好")
]
print("\n--- 三个问题的usage对比 ---")

for label, question in questions:
    resp = client.chat.completions.create(
        model="deepseek-flash",
        messages=[{"role": "user", "content": question}],
    )
    u = resp.usage
    assert u.total_tokens == u.prompt_tokens + u.completion_tokens
    print(f"【{label}】 输入 {u.prompt_tokens} / 输出 {u.completion_tokens} / 合计 {u.total_tokens}")