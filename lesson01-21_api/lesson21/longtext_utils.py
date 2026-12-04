"""
长文本处理工具
"""

import os                                  # 读环境变量
from dotenv import load_dotenv             # 加载 .env 的老朋友
from openai import OpenAI                  # 通用兼容协议客户端（本课只有摘要策略用它）

load_dotenv()                              # 从 lesson21/.env 加载 Key
api_key = os.getenv("DEEPSEEK_API_KEY")    # 取出 Key
print("Key 前 6 位：", api_key[:6] + "***") # 老规矩：只露前 6 位

client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")  # 摘要策略的默认引擎

DEFAULT_CONFIG = {                         # 工具箱的出厂设置——策略参数集中一处，改这不用改代码
    "strategy": "sliding",                 # 压缩策略：truncate / sliding / summarize
    "keep_rounds": 10,                     # sliding 与 summarize 保留的最近轮数
    "max_output": 512,                     # 输出预留
    "window": 8192,                        # 目标窗口——演示用小窗，实战改 131072
    "green_line": 0.8,                     # 绿灯线：压回窗口的 80% 才算安全
}

def estimate_tokens(text):
    """本地粗估 token：中文 1 字≈1 / 西文 4 字符≈1"""
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    return cjk + (len(text) - cjk) // 4

def budget_check(messages, max_output=1024, window=131072, verbose=True):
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
    if verbose:
        print(f"—— 预算审计（窗口 {window}）——")
        for name, tok in parts.items():
            print(f"  {name:<8}{tok:>7} token ｜ {tok / window:6.1%}")
        verdict = ("✗ 超窗——先压缩再调用，硬发必被拒" if ratio > 1 else
                   "⚠ 接近上限——考虑裁剪历史" if ratio > 0.8 else "✓ 余量充足")
        print(f"  合计    {used:>7} / {window} ｜ {ratio:6.1%} ｜ {verdict}\n")
    return ratio <= 1, parts, used

def position_advice(pos):
    """关键信息定位建议：pos 是关键信息在长文本中的位置比例（0=最前，1=最后）"""
    if pos < 0.2:
        return f"位置 {pos:.0%}：开头黄金区，首因效应强——保持不动"
    if pos > 0.8:
        return f"位置 {pos:.0%}：结尾黄金区，近因效应强——保持不动"
    return f"位置 {pos:.0%}：中段盲区（20%~80%），召回率打折——挪到首尾，挪不动就二次校验"

def truncate_head(messages, max_output=512, window=8192, green_line=0.8):
    """策略一 · 头部截断：从最老的消息开始丢，直到回到绿灯线"""
    kept = list(messages)                  # 拷贝一份动刀，原对话不动
    while estimate_tokens("".join(m["content"] for m in kept)) + max_output > window * green_line:
        kept.pop(1 if kept[0]["role"] == "system" else 0)   # system 第一条，永不丢
    return kept

def sliding_window(messages, keep_rounds=10):
    """策略二 · 滑动窗口（角色边界版）：从最新往最老数，每见一条 user 算一轮——连续 user/assistant"""
    system, rest = [], []
    for m in messages:
        (system if m["role"] == "system" else rest).append(m)
    current = rest[-1]                     # 当前问题永远保留——切窗口不能把新问题切掉
    history = rest[:-1]
    start, seen = 0, 0                     # start 是切口；seen 是数到的轮数
    for i in range(len(history) - 1, -1, -1):     # 从最新往最老倒着走
        if history[i]["role"] == "user":
            seen += 1                      # 每见一条 user，就多了一轮
            if seen == keep_rounds:        # 数够轮数：这条 user 就是第 N 轮的起点
                start = i
                break
    kept = history[start:]                 # 历史不足 N 轮时 start=0，全保留
    return system + kept + [current]

def default_summarizer(transcript):
    """默认摘要引擎：真调一次 DeepSeek"""
    resp = client.chat.completions.create(
        model="deepseek-flash",
        messages=[{"role": "user", "content":
                   "把下面这段对话压缩成不超过 80 字的背景摘要，保留关键事实与结论，直接输出摘要：\n"
                   + transcript}],
        temperature=0,
        max_tokens=100,
    )
    return resp.choices[0].message.content.strip()

def summarize_old(messages, keep_rounds=10, summarizer=default_summarizer):
    """策略三 · 递归摘要：旧历史压成摘要、最近几轮保留原文"""
    system, rest = [], []
    for m in messages:
        (system if m["role"] == "system" else rest).append(m)
    current = rest[-1]
    history = rest[:-1]
    old, recent = history[:-keep_rounds * 2], history[-keep_rounds * 2:]  # 旧对话对半切饭，前一半大模型压缩
    transcript = "\n".join(f"{m['role']}: {m['content']}" for m in old)
    summary = summarizer(transcript)       # 引擎在这换：真引擎花钱，假引擎免费
    memo = {"role": "system", "content": "[更早对话的摘要]" + summary}
    return system + [memo] + recent + [current]


def fit_messages(messages, config=None, summarizer=default_summarizer):
    """总装入口：预算检查 → 没超原样回 / 超了按策略压缩 → 复审 → 返回（新消息, 所用策略, 复审占比）"""
    cfg = dict(DEFAULT_CONFIG)             # 拷贝
    if config:
        cfg.update(config)                 # 用户配置覆盖默认值——策略可配置化就这一行
    ok, _, used = budget_check(messages, cfg["max_output"], cfg["window"], verbose=False)
    if ok:
        return messages, "none", used / cfg["window"]       # 绿灯：一刀不切，原样返回
    if cfg["strategy"] == "truncate":
        result = truncate_head(messages, cfg["max_output"], cfg["window"], cfg["green_line"])
    elif cfg["strategy"] == "summarize":
        result = summarize_old(messages, cfg["keep_rounds"], summarizer)
    else:
        result = sliding_window(messages, cfg["keep_rounds"])
    ok2, _, used2 = budget_check(result, cfg["max_output"], cfg["window"], verbose=False)
    return result, cfg["strategy"], used2 / cfg["window"]

def _chat(n_rounds=2):
    """测试用的小对话：system + n 轮严格交替问答 + 当前问题"""
    msgs = [{"role": "system", "content": "你是客服助手。"}]
    for i in range(n_rounds):
        msgs.append({"role": "user", "content": f"第{i + 1}问：物流什么时候更新？"})
        msgs.append({"role": "assistant", "content": f"第{i + 1}答：一般 48 小时内同步。"})
    msgs.append({"role": "user", "content": "退款多久到账？"})
    return msgs

def test_fit_passthrough():
    """没超窗的对话：一刀不切原样返回，策略名 none"""
    chat = _chat(2)
    result, strategy, ratio = fit_messages(chat)
    assert strategy == "none"
    assert result == chat                   # 同一段消息，一个字没动

test_fit_passthrough()
print("  PASS test_fit_passthrough")

def test_fit_overflow_sliding():
    """超窗对话 + 默认 sliding 策略：压回绿灯，system 与当前问题都活着"""
    chat = _chat(14)                        # 14 轮 ≈ 334 token，配 300 小窗必超
    result, strategy, ratio = fit_messages(chat, {"window": 300, "max_output": 32, "keep_rounds": 2})
    assert strategy == "sliding"
    assert result[0]["role"] == "system"   # system 永不丢
    assert result[-1]["content"] == "退款多久到账？"   # 当前问题永远保留
    assert ratio <= 1                       # 复审绿灯

test_fit_overflow_sliding()
print("  PASS test_fit_overflow_sliding")

def test_sliding_role_boundary():
    """连续两条 assistant 也不切歪：按 user 计轮，每轮自带问题"""
    chat = [
        {"role": "system", "content": "你是客服助手。"},
        {"role": "user", "content": "第一问：查物流"},
        {"role": "assistant", "content": "第一答（上）：已定位订单"},
        {"role": "assistant", "content": "第一答（下）：物流明天更新"},   # 现实：模型分两条发
        {"role": "user", "content": "退款多久到账？"},
    ]
    kept = sliding_window(chat, keep_rounds=1)
    assert kept[1]["role"] == "user"        # 切口必须是 user——旧版这里会是 assistant（切歪）
    assert kept[1]["content"] == "第一问：查物流"
    assert kept[-1]["content"] == "退款多久到账？"

test_sliding_role_boundary()
print("  PASS test_sliding_role_boundary")

def test_summarize_injected():
    """注入假摘要引擎：不真调 API，旧历史照样变成 memo（第 13 课 mock 正道）"""
    def fake_summarizer(transcript):
        return "用户咨询物流与改地址，问题已解决。"
    chat = _chat(6)
    result = summarize_old(chat, keep_rounds=2, summarizer=fake_summarizer)
    assert result[1]["content"].startswith("[更早对话的摘要]")
    assert "物流" in result[1]["content"]    # 假摘要的内容确实进来了
    assert len(result) == 7                 # system + memo + 2 轮（4 条）+ current

test_summarize_injected()
print("  PASS test_summarize_injected")

def test_position_advice():
    """U 型结论三分支：首尾黄金区放行，中段盲区报警"""
    assert "黄金区" in position_advice(0.05)
    assert "黄金区" in position_advice(0.95)
    assert "中段盲区" in position_advice(0.5)

test_position_advice()
print("  PASS test_position_advice")



def fake_history(n):
    """模拟 n 轮问答历史：每轮一问一答约 94 token"""
    msgs = []
    for i in range(n):
        msgs.append({"role": "user", "content": f"第{i + 1}轮提问：订单一直显示待收货但物流三天没更新了，帮我查查是什么情况，顺便问问能不能改收货地址。"})
        msgs.append({"role": "assistant", "content": f"第{i + 1}轮回答：物流信息延迟一般是揽收数据未同步，改地址要在'待发货'状态下操作，我已记录您的反馈，请留意站内信。"})
    return msgs

print("====== 演示：90 轮对话，三种策略各救一次场 ======")
CHAT = ([{"role": "system", "content": "你是电商客服助手，回答要简短准确。"}]
        + fake_history(90)
        + [{"role": "user", "content": "退款多久到账？"}])
budget_check(CHAT, max_output=512, window=8192)            # verbose 默认开：亲眼看红灯

print("—— 三策略各跑一遍（summarize 会真调一次 API，约 0.016 元）——")
for cfg in ({"strategy": "truncate"}, {"strategy": "sliding"}, {"strategy": "summarize"}):
    result, strategy, ratio = fit_messages(CHAT, cfg)
    print(f"  {strategy:<10} {len(CHAT)} 条 → {len(result)} 条 ｜ 复审占比 {ratio:.1%}")

