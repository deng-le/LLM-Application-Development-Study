"""章末实战：四类任务 × 三种组合（裸奔/标准/全家桶），产出决策表写入项目文档"""

from llmkit import LLMClient
import re

client = LLMClient()

# ---------- 任务 1：字段抽取 ----------
EXTRACT_10 = [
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
EX_DEMO = [
    ("下单时一直报错，什么都买不了", ("订单", "bug", "高")),
    ("快递放在驿站三天了，一直没人派送", ("物流", "bug", "低")),
    ("用优惠券下单，优惠金额没扣成，多付了八块钱", ("支付", "bug", "高")),
]
MODULES = ["订单", "支付", "登录", "物流", "其他"]
FTYPES = ["bug", "咨询", "建议"]

# ---------- 任务 2：文本分类 ----------
COMMITS = [
    ("新增用户导出 Excel 功能", "feat"),
    ("修复订单页金额显示错误", "fix"),
    ("更新 README 中的部署步骤", "docs"),
    ("将 UserService 拆分为查询与写入两个类", "refactor"),
    ("升级日志组件 log4j 到 2.23.0", "chore"),
    ("修复支付回调偶现的验签失败", "fix"),
    ("新增订单批量导入接口", "feat"),
    ("补充订单模块的接口文档", "docs"),
    ("清理 pom 中的无用依赖", "chore"),
    ("优化用户列表查询：为 user 表加索引，耗时 2s 降至 200ms", "fix"),
    ("统一代码缩进为 4 空格", "refactor"),
    ("修复移动端登录页样式错位", "fix"),
    ("新增深色模式支持", "feat"),
    ("修正注释中的接口地址错误", "docs"),
    ("删除未使用的旧版支付工具类", "refactor"),
    ("配置 CI 流水线的构建脚本", "chore"),
    ("修复定时任务重复执行的竞态问题", "fix"),
    ("新增消息中心未读数角标", "feat"),
    ("整理常量类，按模块分组", "refactor"),
    ("修正用户手册里的过期截图", "docs"),
]
LABELS = ["feat", "fix", "docs", "refactor", "chore"]
CL_DEMO = [("新增收藏夹批量删除功能", "feat"), ("修复收藏夹无法删除的问题", "fix"), ("更新收藏夹接口文档", "docs")]

# ---------- 任务 3：多步推理 ----------
MATH_6 = [
    ("拼单满 300 打 75 折，订单共 320 元，其中 20 元是不参与折扣的运费，实付多少元？", 245),
    ("会员卡充值 500 送 100，用会员价 9 折购买 200 元商品从卡内扣款，卡里还剩多少元？", 420),
    ("订单 268 元，店铺有满 200 减 30 和满 100 减 10 两张可叠加的券，自动用最优组合，实付多少元？", 228),
    ("快递首重 1kg 收 8 元，续重每 kg 加 3 元（不足 1kg 按 1kg 计），包裹 3.5kg 运费多少元？", 17),
    ("满 199 减 40 的券，用户买了 3 件单价 69 元的商品，另付 12 元运费险，实付多少元？", 179),
    ("价格 480 元的商品，先降价 15%，再叠加会员 95 折，最后用 50 元券，实付多少元？", 337.6),
]
MATH_DEMO = [("原价 150 元打 8 折，实付多少元？", 120), ("满 100 减 20，订单 150 元，实付多少元？", 130)]

# ---------- 任务 4：写作生成 ----------
PROPOSAL = """
# 订单系统异步化改造方案

## 背景
当前订单创建走同步调用，大促峰值期下单接口 P99 达 2.8 秒，超时率 3%，需要改造。

## 方案
1. 引入消息队列，订单创建改为异步：下单接口只做参数校验和订单落库，库存扣减、优惠券核销、通知发送全部交给 MQ 消费者处理。
2. 消费者服务单独部署 2 个实例消费订单消息，处理成功后更新订单状态。
3. 上线方式：新版一次性全量切换，切换后观察一周，有问题再改。

## 预期收益
下单接口 P99 预计降至 300ms 以内，超时率降至 0.5% 以下。"""

CHECKLIST = [
    "清单1：新引入的 MQ 与消费者自身的故障预案（挂了/丢消息怎么办），意见是否指出？",
    "清单2：上线方式的风险（全量切换无灰度、无回滚路径），意见是否指出？",
    "清单3：峰值容量与消息积压的估算缺失，意见是否要求补充？",
    "清单4：异步后的数据一致性（消息丢失、重复消费的幂等处理），意见是否提及？",
]
MINES = {
    "容灾": ["故障", "单点", "容灾", "降级", "兜底", "高可用", "可用性"],
    "回滚": ["回滚", "灰度"],
    "容量": ["容量", "峰值", "积压", "扩容", "吞吐"],
    "一致性": ["幂等", "重复消费", "一致性", "丢失", "至少一次", "对账"],
}

print(f"四类任务就绪：抽取 {len(EXTRACT_10)} 条 ｜ 分类 {len(COMMITS)} 条 ｜ 推理 {len(MATH_6)} 题 ｜ 写作 1 份（零费用）")


def demo_block(examples, fmt):
    """把示例列表拼成 prompt 的示例区"""
    return "示例：\n\n" + "\n\n".join(fmt(t, w) for t, w in examples)


def build_extract(combo):
    """抽取 prompt：A 糙指令 ｜ B +三件套 ｜ C +推理行（CoT）"""
    rule = "输出要求：每条一行，格式'序号. 模块=xx 类型=xx 紧急=xx'，只写结果。"
    if combo == "C":
        rule = ('输出要求：每条一行，格式"序号. 推理：一句话判断依据 ｜ '
                '结论：模块=xx 类型=xx 紧急=xx"。')
    parts = ["你是电商 App 的客服工单预处理助手。对下面每条用户反馈抽取三个字段。\n\n"
             "字段与取值：\n- 模块：订单 / 支付 / 登录 / 物流 / 其他\n"
             "- 类型：bug / 咨询 / 建议\n- 紧急：高 / 低"]
    if combo != "A":
        parts.append(demo_block(EX_DEMO, lambda t, w: f"输入：{t}\n输出：模块={w[0]} 类型={w[1]} 紧急={w[2]}"))
    lines = [f"{i}. {t}" for i, (t, _) in enumerate(EXTRACT_10, 1)]
    parts.append(rule + "\n\n反馈列表：\n" + "\n".join(lines))
    return "\n\n".join(parts)


def build_classify(combo):
    """分类 prompt：A 裸指令 ｜ B +3 示例 ｜ C +一句理由（CoT）"""
    rule = "输出要求：每行一条'序号. 类别'，只写类别。"
    if combo == "C":
        rule = "输出要求：每行一条'序号. 理由一句话 ｜ 类别'。"
    parts = ["把下面 20 条 Git 提交说明逐条分类，类别只能从五个里选：\n"
             "feat=新增功能 ｜ fix=修复缺陷 ｜ docs=文档 ｜ refactor=重构 ｜ chore=构建/杂项"]
    if combo != "A":
        parts.append(demo_block(CL_DEMO, lambda t, w: f"输入：{t}\n输出：{w}"))
    lines = [f"{i}. {t}" for i, (t, _) in enumerate(COMMITS, 1)]
    parts.append(rule + "\n\n提交列表：\n" + "\n".join(lines))
    return "\n\n".join(parts)


def build_math(combo):
    """推理 prompt：A 直接要答案 ｜ B +2 道例题 ｜ C +显式推理（CoT）"""
    if combo == "C":
        rule = ('要求：每题两行——"第N题. 推理：一步步计算"和"第N题. 答案：数值"。答案只写数值。')
    else:
        rule = "要求：每题一行'第N题. 数值'，只写答案，不要过程和单位。"
    parts = ["你是电商运营助理，解答下面的计算题。\n\n" + rule]
    if combo != "A":
        parts.append(demo_block(MATH_DEMO, lambda q, a: f"题目：{q}\n答案：{a:g}"))
    lines = [f"{i}. {q}" for i, (q, _) in enumerate(MATH_6, 1)]
    parts.append("题目：\n" + "\n".join(lines))
    return "\n\n".join(parts)


def build_write(combo):
    """写作 prompt：A 裸指令 ｜ B 限 3 条（结构约束替代长文本示例） ｜ C 同 B（自检环在 run_combo 里套）"""
    limit = "- 最多 3 条，只提你认为最关键的问题\n" if combo != "A" else ""
    return f"""你是资深后端架构师，评审下面的技术改造方案。

输出格式：
## 主要问题
- 每条格式：[风险点] 问题描述 ｜ 修改建议
{limit}## 修订建议汇总
- 最多 3 条，按优先级排序

约束：只提方案文本中真实存在的问题，不脑补；不加开场白。

方案如下：
{PROPOSAL}"""

def parse_extract(text):
    got = {}
    for line in text.splitlines():
        m = re.search(r"(\d+)[.、].*?模块=([^ ]+?)\s+类型=([^ ]+?)\s+紧急=([^ ]+)", line)
        if m:
            i, mod, ft, ug = m.groups()
            if mod in MODULES and ft in FTYPES and ug in ("高", "低"):
                got[int(i)] = (mod, ft, ug)
    return [got.get(i) for i in range(1, len(EXTRACT_10) + 1)]


def parse_labels(text):
    got = {}
    for line in text.splitlines():
        m = re.search(r"(\d+)[.、].*?(feat|fix|docs|refactor|chore)\b", line)
        if m:
            got[int(m.group(1))] = m.group(2)
    return [got.get(i) for i in range(1, len(COMMITS) + 1)]


def parse_math(text):
    got = {}
    for line in text.splitlines():
        m = re.search(r"第?(\d+)题?[.、]\s*(?:答案[：:])?\s*([\d.]+)\s*(?:元|单|%)?\s*$", line)
        if m:
            got[int(m.group(1))] = float(m.group(2))
    return [got.get(i) for i in range(1, len(MATH_6) + 1)]


def hits(text):
    return sum(any(w in text for w in words) for words in MINES.values())


def ask(prompt, preset="extraction"):
    return client.chat([{"role": "user", "content": prompt}],
                       scene="combo-table", preset=preset, max_tokens=8000)


def run_combo(task, combo):
    """跑一格：返回 (得分, 满分, 输出token, 秒)——写作 C 组合内含自检环（3 次调用）"""
    if task == "抽取":
        r = ask(build_extract(combo))
        preds, want = parse_extract(r.content), [w for _, w in EXTRACT_10]
        score = sum(1 for w, g in zip(want, preds) if g is not None and tuple(g) == tuple(w))
        return score, len(want), r.completion_tokens, r.secs
    if task == "分类":
        r = ask(build_classify(combo))
        preds, want = parse_labels(r.content), [w for _, w in COMMITS]
        score = sum(1 for w, g in zip(want, preds) if g == w)
        return score, len(want), r.completion_tokens, r.secs
    if task == "推理":
        r = ask(build_math(combo))
        preds, want = parse_math(r.content), [a for _, a in MATH_6]
        score = sum(1 for w, g in zip(want, preds) if g is not None and g == w)
        return score, len(want), r.completion_tokens, r.secs
    # 写作
    draft = ask(build_write(combo), preset="fast")
    tokens, secs, final = draft.completion_tokens, draft.secs, draft.content
    if combo == "C":   # 自检环：审稿人判清单 → 作者修订（第 09 课资产）
        review = ask(f"你是评审意见的审稿人——你不是作者，职责是挑漏。对照清单逐条检查：\n"
                     f"{chr(10).join(CHECKLIST)}\n"
                     f"输出：每条一行'清单N：通过/未通过 ｜ 理由'；最后'补充建议：一句话'。\n\n"
                     f"评审意见初稿：\n{final}", preset="fast")
        revise = ask(f"你是评审意见的作者，按审稿结果修订：通过的保留，未通过的补正；"
                     f"输出完整修订稿，格式同初稿，不加解释。\n\n审稿结果：\n{review.content}"
                     f"\n\n初稿：\n{final}", preset="fast")
        tokens += review.completion_tokens + revise.completion_tokens
        secs += review.secs + revise.secs
        final = revise.content
    return hits(final), len(MINES), tokens, secs


TASKS = ["抽取", "分类", "推理", "写作"]
COMBOS = [("A", "裸奔"), ("B", "标准"), ("C", "全家桶")]
matrix = {}
for task in TASKS:   # 14 次调用（写作 C 含自检环）：约 0.8 元
    for key, name in COMBOS:
        score, total, tokens, secs = run_combo(task, key)
        matrix[(task, key)] = (score, total, tokens, secs)
        print(f"  {task}×{name}：{score}/{total}（{score / total:.0%}）"
              f" ｜ 输出 {tokens} token ｜ {secs:.0f}s")

print(f"\n{'=' * 56}\n【第 2 章决策表（单次实测，方向参考）】\n{'=' * 56}")
rows = ["| 任务 | 裸奔 | 标准（+示例） | 全家桶（+CoT/自检） | 推荐 | 理由 |",
        "|---|---|---|---|---|---|"]
picks = {}
for task in TASKS:
    cells = []
    for key, _ in COMBOS:
        s, t, tok, _ = matrix[(task, key)]
        cells.append(f"{s / t:.0%}（{tok}tok）")
    a, b, c = [matrix[(task, k)][0] / matrix[(task, k)][1] for k in ("A", "B", "C")]
    if b - a < 0.05:   # 示例没吃到收益 → 模型裸奔就会，省下示例的挑选与维护
        pick, why = "裸奔", f"裸奔已 {a:.0%}，示例增量在噪声内——省下示例维护成本"
    elif c - b < 0.05: # 增强件没吃到收益 → 到示例为止
        pick, why = "标准", f"示例吃到收益（{a:.0%}→{b:.0%}），增强件增量在噪声内"
    else:
        pick, why = "全家桶", f"增强件仍有增量（{b:.0%}→{c:.0%}），质量优先时上"
    if task == "写作" and pick == "裸奔":
        pick, why = "标准", f"命中是钝尺子（：裸奔靠海量输出凑命中，限条数更聚焦；要见人的稿子再加自检"
    picks[task] = (pick, why)
    rows.append(f"| {task} | {cells[0]} | {cells[1]} | {cells[2]} | **{pick}** | {why} |")
for r in rows:
    print(" ", r)

with open("决策表.md", "w", encoding="utf-8") as f:
    f.write("# 第 2 章决策表：任务类型 → 推荐组合\n\n")
    f.write("> 单次实测数据，方向参考；严格对比要走第 5 章评测（多样本+多次运行）\n\n")
    f.write("\n".join(rows) + "\n")
print("\n已写入 lesson38/决策表.md——下周的真实任务，先查这张表选组合，跑完回来修订它")