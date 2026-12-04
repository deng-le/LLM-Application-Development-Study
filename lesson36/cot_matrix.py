"""CoT 决策实验
难题（计算/逻辑）开CoT是“花钱买准确”，简单题（提取/分类）开CoT是“花冤枉钱”
"""

from llmkit import LLMClient

client = LLMClient()

MATH_PROBLEMS = [   # 10 道电商场景计算题：多步计算，埋了进位/叠加/基数/漏步陷阱
    ("一件商品原价 200 元，打 8 折后再用 30 元优惠券，实付多少元？", 130),
    ("用户买了 3 件单价 45 元的商品，运费 8 元，用满 120 减 20 的券，实付多少元？", 123),
    ("拼单满 300 打 75 折，订单共 320 元，其中 20 元是不参与折扣的运费，实付多少元？", 245),
    ("会员卡充值 500 送 100，用会员价 9 折购买 200 元商品从卡内扣款，卡里还剩多少元？", 420),
    ("商品成本 60 元，售价 90 元，促销降价 15 元后，毛利率是百分之多少？（只写数字）", 20),
    ("订单 268 元，店铺有满 200 减 30 和满 100 减 10 两张可叠加的券，自动用最优组合，实付多少元？", 228),
    ("商品 299 元预售，付定金 50 元抵 80 元，尾款多少元？", 219),
    ("快递首重 1kg 收 8 元，续重每 kg 加 3 元（不足 1kg 按 1kg 计），包裹 3.5kg 运费多少元？", 17),
    ("满 199 减 40 的券，用户买了 3 件单价 69 元的商品，另付 12 元运费险，实付多少元？", 179),
    ("价格 480 元的商品，先降价 15%，再叠加会员 95 折，最后用 50 元券，实付多少元？", 337.6),
]

print(f"数学题就绪：{len(MATH_PROBLEMS)} 道（纯本地打印，零费用）")

EXTRACT_10 = [   # 抽取任务 10 条子集（含 6 条雷区）：来自 lesson34/35 的老战场
    ("微信支付一直转圈，钱扣了但订单没生成", ("支付", "bug", "高")),
    ("快递显示已签收，但我没收到货", ("物流", "bug", "低")),
    ("能不能支持下单时备注发票抬头", ("订单", "建议", "低")),
    ("优惠券用不了，提示已过期但我刚领的", ("支付", "bug", "高")),
    ("物流信息三天没更新", ("物流", "bug", "低")),
    ("希望支持暗黑模式", ("其他", "建议", "低")),
    ("怎么开通会员", ("支付", "咨询", "低")),
    ("发票抬头写错了，能改吗", ("订单", "咨询", "低")),
    ("银行卡绑定一直失败", ("支付", "bug", "低")),
    ("商品评价提交失败", ("订单", "bug", "低")),
]

TYPICAL = ("下单时一直报错，什么都买不了", ("订单", "bug", "高"))          # 第 07 课三件套原班人马
BOUNDARY = ("快递放在驿站三天了，一直没人派送", ("物流", "bug", "低"))
TRICKY = ("用优惠券下单，优惠金额没扣成，多付了八块钱", ("支付", "bug", "高"))
PICKED = [TYPICAL, BOUNDARY, TRICKY]

MODULES = ["订单", "支付", "登录", "物流", "其他"]
FTYPES = ["bug", "咨询", "建议"]

print(f"抽取子集就绪：{len(EXTRACT_10)} 条，其中 6 条雷区（纯本地打印，零费用）")

def build_math(cot):
    """数学题 prompt：cot=False 直接要答案；cot=True 先推理后答案（结论带标记锚点）"""
    lines = [f"{i}. {q}" for i, (q, _) in enumerate(MATH_PROBLEMS, 1)]
    if cot:
        rule = ('要求：每题两行——第一行"第N题. 推理：一步步写出计算过程"，'
                '第二行"第N题. 答案：数值"。答案只写数值，不要单位。')
    else:
        rule = "要求：每题一行，格式'第N题. 数值'，只写答案，不要计算过程和单位。"
    return "你是电商运营助理，解答下面的计算题。\n\n" + rule + "\n\n题目：\n" + "\n".join(lines)


def build_extract(cot):
    """抽取 prompt：两组共用糙指令+三件套示例，唯一差异是要不要先写推理"""
    demo = [f"输入：{text}\n输出：模块={m} 类型={t} 紧急={u}"
            for text, (m, t, u) in PICKED]
    lines = [f"{i}. {text}" for i, (text, _) in enumerate(EXTRACT_10, 1)]
    if cot:
        rule = ('输出要求：每条一行，格式"序号. 推理：一句话判断依据 ｜ '
                '结论：模块=xx 类型=xx 紧急=xx"。')
    else:
        rule = "输出要求：每条一行，格式'序号. 模块=xx 类型=xx 紧急=xx'，只写结果。"
    return "\n\n".join([
        "你是电商 App 的客服工单预处理助手。对下面每条用户反馈抽取三个字段。\n\n"
        "字段与取值：\n- 模块：订单 / 支付 / 登录 / 物流 / 其他\n"
        "- 类型：bug / 咨询 / 建议\n- 紧急：高 / 低",
        "示例：\n\n" + "\n\n".join(demo),
        rule + "\n\n反馈列表：\n" + "\n".join(lines),
    ])


import re


def parse_math(text):
    """抠每题答案数值：认'第N题. 答案：x'与'第N题. x'两种行；抠不出记 None"""
    got = {}
    for line in text.splitlines():
        m = re.search(r"第?(\d+)题?[.、]\s*(?:答案[：:])?\s*([\d.]+)\s*(?:元|单|%)?\s*$", line)
        if m:
            got[int(m.group(1))] = float(m.group(2))
    return [got.get(i) for i in range(1, len(MATH_PROBLEMS) + 1)]


def parse_extract(text):
    """抠三字段：序号行内任意位置的'模块=xx 类型=xx 紧急=xx'（兼容推理+结论行）"""
    got = {}
    for line in text.splitlines():
        m = re.search(r"(\d+)[.、].*?模块=([^ ]+?)\s+类型=([^ ]+?)\s+紧急=([^ ]+)", line)
        if m:
            i, mod, ft, ug = m.groups()
            if mod in MODULES and ft in FTYPES and ug in ("高", "低"):
                got[int(i)] = (mod, ft, ug)
    return [got.get(i) for i in range(1, len(EXTRACT_10) + 1)]

def run_cell(task, cot, repeat, show_detail=True):
    """跑 2×2 表的一格：一个任务 × 一个 CoT 状态；漂移自动重试一次"""
    if task == "数学":
        prompt, parse = build_math(cot), parse_math
    else:
        prompt, parse = build_extract(cot), parse_extract
    for attempt in (1, 2):   # 漂移重试：老规矩，计运气不计实力
        r = client.chat([{"role": "user", "content": prompt}],
                        scene="cot-matrix", preset="extraction", max_tokens=8000)
        preds = parse(r.content)
        fmt_ok = sum(1 for p in preds if p is not None)
        if fmt_ok >= len(preds) * 0.6 or attempt == 2:
            break
        print(f"  （第{attempt}跑格式漂移 {fmt_ok}/{len(preds)}，自动重试）")
    want = [ans for _, ans in MATH_PROBLEMS] if task == "数学" \
        else [w for _, w in EXTRACT_10]
    correct = sum(1 for w, g in zip(want, preds)
                  if g is not None and (g == w if task == "数学" else tuple(g) == tuple(w)))
    label = f"{task}×{'开' if cot else '关'}CoT·第{repeat}跑"
    print(f"\n{'=' * 56}\n【{label}】\n{'=' * 56}")
    if show_detail:
        for i, ((src, w), g) in enumerate(zip(MATH_PROBLEMS if task == "数学" else EXTRACT_10,
                                              preds), 1):
            if g is None or (g != w if task == "数学" else tuple(g) != tuple(w)):
                print(f"  ✗ {i:>2} ｜ {src}")
                print(f"       期望 {w} ｜ 实际 {g if g is not None else '解析失败'}")
    print(f"—— 正确 {correct}/{len(want)} ｜ 可解析 {fmt_ok}/{len(preds)}"
          f" ｜ 输出 {r.completion_tokens} token ｜ {r.secs:.1f}s"
          f" ｜ finish={r.finish_reason}")
    return {"task": task, "cot": cot, "correct": correct, "fmt": fmt_ok,
            "out_tokens": r.completion_tokens, "secs": r.secs}


CELLS = [(t, c) for t in ["数学", "抽取"] for c in [False, True]]   # 2×2 四格
REPEATS = 3

results = {}
for task, cot in CELLS:   # 2×2 × 3 跑 = 12 次调用，约 1 元
    results[(task, cot)] = [run_cell(task, cot, k, show_detail=(k == 1))
                            for k in range(1, REPEATS + 1)]

print(f"\n{'=' * 56}\n【2×2 决策表（每格 {REPEATS} 跑取均值，剔除漂移跑）】\n{'=' * 56}")
print(f"{'任务':<6}{'CoT':<6}{'正确率':>8}{'耗时/次':>9}{'输出token/次':>13}{'漂移':>6}")
table = {}
for (task, cot), runs in results.items():
    clean = [x for x in runs if x["fmt"] >= (len(MATH_PROBLEMS) if task == "数学"
                                             else len(EXTRACT_10)) * 0.6]
    drift = len(runs) - len(clean)
    if not clean:
        print(f"{task:<6}{'开' if cot else '关':<6}（全部漂移）")
        continue
    total = len(MATH_PROBLEMS) if task == "数学" else len(EXTRACT_10)   # 数学按题数、抽取按条数
    table[(task, cot)] = (sum(x["correct"] for x in clean) / len(clean),
                          sum(x["secs"] for x in clean) / len(clean),
                          sum(x["out_tokens"] for x in clean) / len(clean))
    print(f"{task:<6}{'开' if cot else '关':<6}"
          f"{table[(task, cot)][0] / total:>8.0%}"
          f"{table[(task, cot)][1]:>8.1f}s{table[(task, cot)][2]:>12.0f}"
          f"{(f'{drift}次' if drift else '—'):>6}")

m_off, m_on = table[("数学", False)], table[("数学", True)]
e_off, e_on = table[("抽取", False)], table[("抽取", True)]
print(f"\n数学题：开 CoT 正确率 {(m_on[0] - m_off[0]) / 10:+.0f} 题，"
      f"耗时 {(m_on[1] - m_off[1]):+.0f}s，输出 token {m_on[2] / m_off[2]:.1f} 倍")
print(f"抽取题：开 CoT 正确率 {(e_on[0] - e_off[0]) / 10:+.0%}，"
      f"耗时 {(e_on[1] - e_off[1]):+.0f}s，输出 token {e_on[2] / e_off[2]:.1f} 倍")
print("\n决策表结论（按实测填写你的版本）：")
print("  推理/计算类任务 → 显式 CoT 值不值得开，看正确率增量 vs token 倍数")
print("  简单抽取/分类 → 看 CoT 是添乱还是无感，成本列说了算")