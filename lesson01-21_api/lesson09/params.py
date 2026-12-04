"""
将模型参数细节进行组装
"""
import os                                  # 读环境变量
from dotenv import load_dotenv             # 加载 .env 的老朋友
from openai import OpenAI                  # 通用兼容协议客户端

load_dotenv()                              # 从 lesson09/.env 加载 Key
api_key = os.getenv("DEEPSEEK_API_KEY")    # 取出 Key
print("Key 前 6 位：", api_key[:6] + "***") # 老规矩：只露前 6 位

client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")  # 同一家门口，同一把套路

PRESETS = {                                # 四套参数预设："场景 → 参数"决策表的代码化
    "extraction": {
        "model": "deepseek-flash", "temperature": 0, "max_tokens": 300,
        "reason": "抽取/解析：答案唯一要复现，低温锁稳 + 紧上限",
    },
    "fast": {
        "model": "deepseek-flash", "temperature": 0.3, "max_tokens": 200,
        "reason": "分类/客服：要快要省，轻量款 + 低中温 + 小上限",
    },
    "creative": {
        "model": "deepseek-flash", "temperature": 1.1, "max_tokens": 800,
        "reason": "文案/头脑风暴：要发散，高温 + 大上限容纳长文",
    },
    "reasoning": {
        "model": "deepseek-v4-pro", "temperature": 0, "max_tokens": None,
        "reason": "数学/逻辑/代码难题：推理款，不掐思考（第08课结论）",
    },
}

print("当前参数决策表：")
for name, p in PRESETS.items():
    mt = p["max_tokens"] if p["max_tokens"] else "不限"
    print(f"  {name:<11} model={p['model']:<17} t={p['temperature']:<4} max_tokens={mt}")

def build_messages(user, system=None):     # 从 lesson03/roles.py 组装函数
    """顺序组装 messages：system，user"""
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": user})
    return messages

def ask_with_preset(preset_name, user, system=None):
    """参数细节全在 PRESETS 里"""
    p = PRESETS[preset_name]
    kwargs = {                             # 请求参数 =
        "model": p["model"],
        "messages": build_messages(user, system),
        "temperature": p["temperature"],
    }
    if p["max_tokens"]:
        kwargs["max_tokens"] = p["max_tokens"]
    resp = client.chat.completions.create(**kwargs)
    return resp.choices[0].message.content