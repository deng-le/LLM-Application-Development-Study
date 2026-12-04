"""
role三种角色
"""

import os  # 读环境变量要用到它
from dotenv import load_dotenv
# 通用的兼容写一客户端
from openai import OpenAI

load_dotenv()
api_key = os.getenv("DEEPSEEK_API_KEY")  # 按变量名把 Key 取出来
print("Key 前 6 位：", api_key[:6] + "***")

# 告诉客户端: 用这把钥匙, 去这家门口
client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")

import json  # 只为把组装结果打印的更好看


def build_messages(user, system=None, history=None):
    """
    按照剧本顺序组装 messages: system 是导演设定, history 是演过的戏, user 是本轮台词
    """
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    if history:
        messages.extend(history)  # 注意是 extend: 把历史一条条铺进来
    messages.append({"role": "user", "content": user})
    return messages


# 组装一份演示剧本
# demo = build_messages(
#     system="你是一个说话简洁的技术顾问",
#     history=[
#         {"role": "user", "content": "什么是 API?"},
#         {"role": "assistant", "content": "API 是程序之间约定好的调用方式"}
#     ],
#     user="再举一个生活化的例子"
# )
# print(json.dumps(demo, ensure_ascii=False, indent=2))


def ask(messages, label=""):
    """
    实验台: 把剧本递给模型, 打印 标签 回答正文 token消耗:
    """
    print("=" * 40)
    print(f"[{label}]共 {len(messages)}条消息")
    resp = client.chat.completions.create(
        model="deepseek-flash",
        messages=messages
    )
    print(resp.choices[0].message.content)
    print(f"本次消耗{resp.usage.total_tokens}")
    print()


history = [
    {"role": "user", "content": "我叫小明, 最喜欢喝美式咖啡"},
    {"role": "assistant", "content": "你叫小明! 记住啦, 你最爱美式咖啡"}
]

# ask(build_messages(user="我刚才说我最喜欢喝什么?"),
#     label="实验1a 不带历史"
#     )
# ask(build_messages(user="我刚才说我最喜欢喝什么?", history=history),
#     label="实验1b 带上历史"
#     )

# ask(build_messages(user="用一句话介绍 Python"),
#     label="实验2a 无system"
#     )

# ask(build_messages( system="你是一位只用文言文回答的老先生, 任何回答都不许出现现代白话" ,
#                     user="用一句话介绍 Python"),
#     label="实验2b 有system"
#     )
#

"""
要放前面，不然可能不正确
"""
# wrong_order = [
#     {"role": "user", "content": "用一句话介绍 Python"},
#     {"role": "system", "content": "你是一位只用文言文回答的老先生, 任何回答都不许出现现代白话"}
# ]
# ask(wrong_order, label="实验3 将system放错位置")

# multimodal_style = {                       # 阶段16 的消息形态预览：content 变成了"内容段"数组
#     "role": "user",
#     "content": [
#         {"type": "text", "text": "这张图里有什么？"},
#         {"type": "image_url", "image_url": {"url": "https://example.com/cat.png"}},
#     ],
# }
# print("预告：阶段16 多模态会用的消息形态（本课只看形状，不发送）")
# print(json.dumps(multimodal_style, ensure_ascii=False, indent=2))