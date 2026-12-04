"""
溢出处理策略：截断、滑窗和摘要
"""
import os                                  # 读环境变量
from dotenv import load_dotenv             # 加载 .env 的老朋友
from openai import OpenAI                  # 通用兼容协议客户端

load_dotenv()                              # 从 lesson20/.env 加载 Key
api_key = os.getenv("DEEPSEEK_API_KEY")    # 取出 Key
print("Key 前 6 位：", api_key[:6] + "***") # 老规矩：只露前 6 位

client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")  # 同一家门口，同一把套路

def estimate_tokens(text):
    """本地粗估 token：中文 1 字≈1 / 西文 4 字符≈1"""
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    return cjk + (len(text) - cjk) // 4

def budget_check(messages, max_output=1024, window=131072):
    """调用前的预算审计"""
    system = messages[0]["content"] if messages[0]["role"] == "system" else ""
    current = messages[-1]["content"]
    history = "".join(m["content"] for m in messages[1:-1])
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
        verdict = f" 超窗 {used - window} token——先压缩再调用，硬发必被拒"
    elif ratio > 0.8:
        verdict = " 接近上限——输出预留会被挤压，考虑裁剪历史"
    else:
        verdict = "✓ 余量充足"
    print(f"  合计    {used:>7} / {window} ｜ {ratio:6.1%} ｜ {verdict}\n")
    return ratio <= 1, parts, used

def fake_history(n):
    """模拟 n 轮问答历史：每轮一问一答约 94 token"""
    msgs = []
    for i in range(n):
        msgs.append({"role": "user", "content": f"第{i + 1}轮提问：订单一直显示待收货但物流三天没更新了，帮我查查是什么情况，顺便问问能不能改收货地址。"})
        msgs.append({"role": "assistant", "content": f"第{i + 1}轮回答：物流信息延迟一般是揽收数据未同步，改地址要在'待发货'状态下操作，我已记录您的反馈，请留意站内信。"})
    return msgs

print("第一步：造一段 90 轮的长对话，塞进 8192 的小窗口")
CHAT = ([{"role": "system", "content": "你是电商客服助手，回答要简短准确。"}]
        + fake_history(90)
        + [{"role": "user", "content": "退款多久到账？"}])
budget_check(CHAT, max_output=512, window=8192)

def truncate_head(messages, max_output=512, window=8192):
    """策略一 · 头部截断：从最老的消息开始丢，直到回到绿灯线——最简单"""
    kept = list(messages)                  # 拷贝一份动刀，原对话不动
    while estimate_tokens("".join(m["content"] for m in kept)) + max_output > window * 0.8:
        kept.pop(1 if kept[0]["role"] == "system" else 0)   # system 第一条，永不丢
    print(f"  头部截断：{len(messages)} 条 → {len(kept)} 条（丢了最老的 {len(messages) - len(kept)} 条）")
    return kept

print("第二步：策略一 · 头部截断")
kept1 = truncate_head(CHAT, window=8192)
budget_check(kept1, max_output=512, window=8192)

def sliding_window(messages, keep_rounds=10):
    """策略二 · 滑动窗口：只保留最近 keep_rounds 轮问答——"金鱼记忆"，轮数一调，记忆长短立变"""
    system, rest = [], []
    for m in messages:
        (system if m["role"] == "system" else rest).append(m)
    current = rest[-1]                     # 当前问题永远保留——切窗口不能把新问题切掉
    history = rest[:-1]
    kept = history[-(keep_rounds * 2):]    # 一轮 = 一问一答 = 两条
    print(f"  滑动窗口：{len(history)} 条历史 → 最近 {keep_rounds} 轮（{len(kept)} 条）")
    return system + kept + [current]

print("第三步：策略二 · 滑动窗口（保最近 10 轮）")
kept2 = sliding_window(CHAT, keep_rounds=10)
budget_check(kept2, max_output=512, window=8192)

def summarize_old(messages, keep_rounds=10):
    """策略三 · 递归摘要：旧历史请模型压成一段摘要，最近几轮保留原文——信息留魂，多花一次调用"""
    system, rest = [], []
    for m in messages:
        (system if m["role"] == "system" else rest).append(m)
    current = rest[-1]
    history = rest[:-1]
    old, recent = history[:-keep_rounds * 2], history[-keep_rounds * 2:]
    transcript = "\n".join(f"{m['role']}: {m['content']}" for m in old)
    resp = client.chat.completions.create(    # 摘要也要花钱：一次小调用换一大段历史的"魂"
        model="deepseek-flash",
        messages=[{"role": "user", "content":
                   "把下面这段客服对话压缩成不超过 80 字的背景摘要，保留关键事实与结论，直接输出摘要：\n"
                   + transcript}],
        temperature=0,
        max_tokens=100,
    )
    summary = resp.choices[0].message.content.strip()
    memo = {"role": "system", "content": "[更早对话的摘要]" + summary}
    print(f"  递归摘要：{len(old)} 条旧历史 → 1 条摘要（约 {estimate_tokens(summary)} token）")
    return system + [memo] + recent + [current]

print("第四步：策略三 · 递归摘要（会调一次 API，约 8000 token 输入）")
kept3 = summarize_old(CHAT, keep_rounds=10)
budget_check(kept3, max_output=512, window=8192)
print("====== 三策略对账（同一段对话，8192 小窗）======")
for name, msgs in (("原始对话", CHAT), ("头部截断", kept1), ("滑动窗口", kept2), ("递归摘要", kept3)):
    used = sum(estimate_tokens(m["content"]) for m in msgs) + 512
    print(f"{name}：{len(msgs)} 条 ｜ 约 {used} token ｜ 占窗口 {used / 8192:.0%}")