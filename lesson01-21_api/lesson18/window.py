"""
上下文窗口机制
"""

import os                                  # 读环境变量
from dotenv import load_dotenv             # 加载 .env 的老朋友
from openai import OpenAI, BadRequestError # 客户端 + 400 类异常（第 10 课的老朋友）

load_dotenv()                              # 从 lesson18/.env 加载 Key
api_key = os.getenv("DEEPSEEK_API_KEY")    # 取出 Key
print("Key 前 6 位：", api_key[:6] + "***") # 老规矩：只露前 6 位

client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")  # 同一家门口，同一把套路

WINDOW_LIMIT = 131_072                      # 128K：DeepSeek 主力模型的窗口上限（以平台文档为准）

def estimate_tokens(text):
    """本地粗估 token：中文按 1 字 =1，连续西文按 4 =1"""
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")   # 数中文字符
    return cjk + (len(text) - cjk) // 4    # 其余字符按 4 个 1 token 折算


def budget_check(messages, max_output=1024, window=WINDOW_LIMIT):
    """调用前的预算审计：system/历史/当前/输出预留四块过秤——超窗预警抢在请求发出之前"""
    system = messages[0]["content"] if messages[0]["role"] == "system" else ""
    current = messages[-1]["content"]                       # 最后一条视为当前输入
    history = "".join(m["content"] for m in messages[1:-1]) # 夹在中间的都是历史
    parts = {"system": estimate_tokens(system),
             "history": estimate_tokens(history),
             "current": estimate_tokens(current),
             "output": max_output}
    used = sum(parts.values())
    ratio = used / window
    print(f"—— 预算审计（窗口 {window}）——")
    for name, tok in parts.items():
        print(f"  {name:<8}{tok:>7} token ｜ {tok / window:6.1%}")
    if ratio > 1:
        verdict = f"✗ 超窗 {used - window} token——先压缩再调用，硬发必被拒"
    elif ratio > 0.8:
        verdict = "⚠ 接近上限——输出预留会被挤压，考虑裁剪历史"
    else:
        verdict = "✓ 余量充足"
    print(f"  合计    {used:>7} / {window} ｜ {ratio:6.1%} ｜ {verdict}\n")
    return ratio <= 1, parts, used

# print("先给一个正常的多轮对话做体检：")
# demo = [
#     {"role": "system", "content": "你是电商客服助手，回答要简短准确。"},
#     {"role": "user", "content": "退款怎么申请？"},
#     {"role": "assistant", "content": "订单详情页点'退款'，选原因提交即可。"},
#     {"role": "user", "content": "一般多久到账？"},
# ]
# budget_check(demo, max_output=512)

print("超窗现场：把约 218 万 token 进一条消息，看服务器的真实反应")
huge = "上下文窗口实验。" * 3000000            # 240 万字符，本地估算约 218 万 token
print("本地估算：", estimate_tokens(huge), "token——而窗口只有", WINDOW_LIMIT)
try:
    client.chat.completions.create(          # 明知会超，发出去看报错形态
        model="deepseek-flash",
        messages=[{"role": "user", "content": huge}],
        max_tokens=16,
    )
except BadRequestError as e:                 # 400 类错误不可重试
    print("状态码：", e.status_code)
    print("报错信息（形如）：", e.message[:120])

def fake_history(n):
    """模拟 n 轮问答历史：每轮一问一答约 94 token"""
    msgs = []
    for i in range(n):
        msgs.append({"role": "user", "content": f"第{i + 1}轮提问：订单一直显示待收货但物流三天没更新了，帮我查查是什么情况，顺便问问能不能改收货地址。"})
        msgs.append({"role": "assistant", "content": f"第{i + 1}轮回答：物流信息延迟一般是揽收数据未同步，改地址要在'待发货'状态下操作，我已记录您的反馈，请留意站内信。"})
    return msgs

print("同一段对话放进 8192 的小窗口，轮数爬坡再看审计：")
for n in (1, 70, 90):
    msgs = ([{"role": "system", "content": "你是电商客服助手，回答要简短准确。"}]
            + fake_history(n)
            + [{"role": "user", "content": "退款多久到账？"}])
    print(f"（{n} 轮历史）")
    budget_check(msgs, max_output=512, window=8192)
