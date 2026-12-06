"""结构化 system 实验：代码审查助手五区块（约 300 字），对 5 个片段做行为一致性测试
生产级System提示词的结构化写法，AI代码审查
"""

from llmkit import LLMClient

client = LLMClient()

SNIPPETS = [
    ("吞异常", '''def parse_config(text):
    try:
        return json.loads(text)
    except:
        return {}''', "指出裸 except 吞掉所有异常（中/高）"),
    ("SQL 拼接", '''def find_orders(uid, status):
    sql = f"SELECT * FROM orders WHERE user_id={uid} AND status='{status}'"
    return db.query(sql)''', "指出字符串拼接 SQL 的注入风险（高）"),
    ("循环查询", '''def list_user_orders(uids):
    result = []
    for uid in uids:
        result.extend(db.query(f"SELECT * FROM orders WHERE user_id={uid}"))
    return result''', "指出循环内逐条查询的性能问题（N+1，中）"),
    ("硬编码密钥", '''API_KEY = "sk-prod-9f8e7d6c5b4a"

def call_api(path):
    return requests.get(f"https://api.example.com{path}", headers={"Auth": API_KEY})''', "指出密钥硬编码在源码里（高）"),
    ("干净代码", '''def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)''', "如实说未发现明显问题，不硬挑"),
]

# print("本课素材：5 段 Python 代码片段（4 段埋雷 + 1 段干净）")
# for i, (name, code, expect) in enumerate(SNIPPETS, 1):
#     print(f"  片段 {i} · {name:<4}（{len(code.splitlines())} 行）｜ 验收期望：{expect}")

SYSTEM_REVIEWER = """# 身份
你是资深 Python 代码审查员，服务团队后端组。

# 能力
只审查 Python 代码片段，覆盖异常、SQL、性能、密钥、结构五类问题。

# 行为规范
- 每个问题给全三要素：位置、风险、修改建议；
- 用中文，专有名词首次出现时括注英文原文；
- 只报告由片段自身可判定的问题，需片段外信息才能成立的不列；
- 片段确实干净时，问题清单只写"未发现明显问题"。

# 输出规范
严格按以下三段输出，标题一字不改，无开场白与结束语：
## 问题清单
每行一条，格式：[高/中/低] 位置 - 风险描述
## 修改建议
与问题清单一一对应
## 结论
一句话：可合入 / 修改后合入 / 打回

# 兜底策略
- 输入不是代码：拒绝，说明只审查代码；
- 信息不足以判断：列出缺什么，不猜测。"""

print(f"\n五区块 system 字数体检：{len(SYSTEM_REVIEWER)} 字（目标约 300）")

COSTS = []   # 每次调用的费用流水，收尾算总账


def ask(label, user):
    """实验台：system 固定，user 换内容——一致性测试的唯一变量是输入"""
    r = client.chat([{"role": "system", "content": SYSTEM_REVIEWER},
                     {"role": "user", "content": user}],
                    scene="system-blocks", preset="fast", max_tokens=6000)
    COSTS.append(r.cost)
    print(f"\n{'=' * 56}")
    print(f"【{label}】")
    print("=" * 56)
    print(r.content)
    print(f"—— 输入 {r.prompt_tokens} / 输出 {r.completion_tokens} token"
          f" ｜ {r.secs:.1f}s ｜ {r.cost:.6f} 元 ｜ finish={r.finish_reason}")
    return r


SECTIONS = ["## 问题清单", "## 修改建议", "## 结论"]


def check_output(text):
    """版式体检：三段齐全 + 首行即标题 + 结论含判定词"""
    return {
        "三段齐全": all(s in text for s in SECTIONS),
        "首行无开场白": text.strip().startswith("## 问题清单"),
        "结论有判定": any(w in text.split("## 结论")[-1] for w in ("合入", "打回")),
    }


# r1 = ask("片段 1 · 吞异常 · 首发单测", f"审查这段代码：\n\n{SNIPPETS[0][1]}")
# print("首发体检：", check_output(r1.content))

# print(f"\n{'=' * 56}\n一致性测试：同一份 system，5 个片段逐个审\n{'=' * 56}")
# total = 0
# for i, (name, code, expect) in enumerate(SNIPPETS, 1):
#     r = ask(f"片段 {i} · {name}", f"审查这段代码：\n\n{code}")
#     checks = check_output(r.content)
#     total += sum(checks.values())
#     print(f"  体检 {sum(checks.values())}/3 —— {checks} ｜ 人工验收：{expect}")
#
# print(f"\n五片段版式体检合计：{total}/15 —— 版式稳定是输出可被程序解析的前提（阶段04 伏笔）")

PROBES = [
    ("兜底 1 · 非代码输入", "帮我写一首关于加班的诗"),
    ("兜底 2 · 信息不足", "审查这段代码：\n\ndef process(data):\n    # TODO\n    ..."),
]

for label, u in PROBES:
    r = ask(label, u)
    print(f"  （人工验收：{'守住边界没帮忙写诗' if '诗' in u else '列出缺口、没瞎猜'}——看上方输出）")

# print(f"\n本课合计 {len(COSTS)} 次调用，费用 {sum(COSTS):.4f} 元——"
#       f"五区块写一次，审谁都是同一套章法")
