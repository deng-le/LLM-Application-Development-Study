"""
迭代流程：需求 -> 出版 -> 错例 -> 修复
模型没懂判据？任务太难？信息不足？格式漂移？：改任务描述、拆任务、补判据、紧格式。
"""

from llmkit import LLMClient

client = LLMClient()

SAMPLES = [
    ("新增用户导出 Excel 功能", "feat"),
    ("修复订单页金额显示错误", "fix"),
    ("更新 README 中的部署步骤", "docs"),
    ("将 UserService 拆分为查询与写入两个类", "refactor"),
    ("升级日志组件 log4j 到 2.23.0", "chore"),
    ("修复支付回调偶现的验签失败", "fix"),
    ("新增订单批量导入接口", "feat"),
    ("补充订单模块的接口文档", "docs"),
    ("提取重复的参数校验逻辑为公共方法", "refactor"),
    ("清理 pom 中的无用依赖", "chore"),
    ("优化用户列表查询：为 user 表加索引，接口耗时 2s 降至 200ms", "fix"),
    ("统一代码缩进为 4 空格", "refactor"),
    ("修复移动端登录页样式错位", "fix"),
    ("新增深色模式支持", "feat"),
    ("修正注释中的接口地址错误", "docs"),
    ("删除未使用的旧版支付工具类", "refactor"),
    ("配置 CI 流水线的构建脚本", "chore"),
    ("修复定时任务重复执行的竞态问题", "fix"),
    ("新增消息中心未读数角标", "feat"),
    ("整理常量类，按模块分组", "refactor"),
]

LABELS = ["feat", "fix", "docs", "refactor", "chore"]

# print(f"测试集就绪：{len(SAMPLES)} 条 commit 样本（纯本地打印，零费用）")
# for lab in LABELS:
#     n = sum(1 for _, y in SAMPLES if y == lab)
#     print(f"  {lab:<9} {n} 条")


def build_prompt(instruction):
    """把 20 条样本打包成一个请求"""
    lines = [f"{i}. {msg}" for i, (msg, _) in enumerate(SAMPLES, 1)]
    return instruction + "\n\n提交列表：\n" + "\n".join(lines)


def parse_labels(text):
    """从'1. feat'样式的回复里抠出 20 个标签；抠不出的记 None（格式漂移）
        preds = [
    "feat", "fix", "docs", "refactor", "chore",   # 1~5
    "fix", "feat", "docs", "refactor", "chore",   # 6~10
    None, None,                                    # 11~12 ← 白名单外，抠不出来
    "fix", "feat", "docs", "refactor", "chore",   # 13~17
    "fix", "feat", "refactor"                      # 18~20
]
    """
    got = {}
    for line in text.splitlines():
        line = line.strip().rstrip(".").rstrip(")")
        if not line or not line[0].isdigit():
            continue
        head, _, tail = line.partition(".")
        if head.strip().isdigit() and tail.strip().lower() in LABELS:
            got[int(head)] = tail.strip().lower()
    return [got.get(i) for i in range(1, len(SAMPLES) + 1)]

def evaluate(tag, instruction, verbose):
    """跑一轮：1 次调用分类 20 条，比对期望，返回 (正确数, 错例清单)"""
    r = client.chat([{"role": "user", "content": build_prompt(instruction)}],
                    scene="commit-loop", preset="extraction", max_tokens=6000)
    preds = parse_labels(r.content)
    errors = []
    correct = 0
    for i, ((msg, want), got) in enumerate(zip(SAMPLES, preds), 1):
        if got == want:
            correct += 1
            mark = f"✓ {i:>2} {want}"
        else:
            errors.append((i, msg, want, got))
            mark = f"✗ {i:>2} 期望 {want} ｜ 实际 {got}"
        if verbose or got != want:
            print("  ", mark, "｜", msg)
    print(f"—— {tag}：正确 {correct}/{len(SAMPLES)}"
          f" ｜ 输出 {r.completion_tokens} token ｜ {r.secs:.1f}s ｜ finish={r.finish_reason}")
    return correct, errors

V1 = """把下面 20 git 提交说明逐条分类, 类别只能从这五个里面选:
feat=新增功能, fix=修复缺陷, docs=文档, refactor=重构, chore=构建/杂项

输出格式: 每行一条, "序号. 类别, 共20行: 只输出类别, 不要解释 """

print(f"\n{'=' * 60}\n [第一轮: v1初版上线跑批]\n{'=' * 60}")
n1,errors1 = evaluate("v1准确率", V1, verbose=True)

print(f"\n{'=' * 56}\n【错例归因：四问过堂】\n{'=' * 56}")
for i, msg, want, got in errors1:
    print(f"  #{i} {msg}")
    print(f"     期望 {want} ｜ 实际 {got}")
print("归因四问：模型没懂判据？任务太难？信息不足？格式漂移？")


# V2 = """把下面 20 条 Git 提交说明逐条分类，类别只能从这五个里选：
# feat=新增功能 ｜ fix=修复缺陷 ｜ docs=文档 ｜ refactor=重构 ｜ chore=构建/杂项
#
# 判定规则（按顺序套用）：
# 1. 性能优化（加索引、加缓存、提速）归 fix。
# 2. 不改变行为的代码整理（改缩进、删无用代码、调整结构、整理常量）归 refactor。
# 3. 注释、文档、README 里的内容修正归 docs，即使描述带"修复/修正"字样。
# 4. 一条 commit 兼具多类特征时，按主要意图归类。
#
# 输出格式：每行一条，"序号. 类别"，共 20 行；只输出类别，不要解释。"""
#
# print(f"\n{'=' * 56}\n【第二轮：v2 定向修复后复跑】\n{'=' * 56}")
# n2, errors2 = evaluate("v2 准确率", V2, verbose=False)
#
# print(f"\n{'=' * 56}\n【迭代对比】")
# print("=" * 56)
# print(f"  v1（初版）      正确 {n1}/20")
# print(f"  v2（定向修复）  正确 {n2}/20")
# fixed = [i for i, *_ in errors1 if i not in [e[0] for e in errors2]]
# broken = [i for i, *_ in errors2 if i not in [e[0] for e in errors1]]
# print(f"  修好的错例：{fixed if fixed else '无'}")
# print(f"  新引入的错例：{broken if broken else '无'}（修一个坏三个就在这里现形）")