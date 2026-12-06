"""Jinja2 实战——条件、循环、过滤器与空白控制，周报模板三组参数验证"""

from llmkit import LLMClient
from jinja2 import Template

client = LLMClient()

COMMITS = [
    ("缺陷修复", "支付回调验签 bug 修复上线，撤掉了临时的人工重发脚本"),
    ("文档协作", "帮新人小王过了 oncall 流程，写了 5 页交接文档"),
    ("性能优化", "订单导出接口慢查询优化：4.2s 降到 380ms"),
    ("协作推进", " 和平台组对了 v3 灰度白名单的事，卡在他们的排期上 "),
    ("缺陷修复", "周四凌晨发布回滚一次（配置漏发），二次发布成功"),
    ("数据观测", "支付成功率 98.1%（上周 97.2%）"),
    ("缺陷修复", "定位 3 起重复扣款投诉：回调重试风暴，修复排期下周"),
    ("学习成长", "读完《Designing Data-Intensive Applications》第 5、6 章"),
    ("数据观测", "导出接口上线后每天被调 1.2 万次，零告警"),
]

print(f"素材就绪：本周提交 {len(COMMITS)} 条")

def group_commits(commits):
    """把流水按类型聚成有序分组：[(类型名, [条目...]), ...]——分组逻辑留 Python，模板只管排版"""
    groups = {}
    for ctype, text in commits:
        groups.setdefault(ctype, []).append(text)
    return list(groups.items())


def render_weekly(tone, audience=None, template_path="weekly_report.j2"):
    """渲染周报 prompt：tone 三档语气；audience 不传时模板里的 default 兜底"""
    with open(template_path, encoding="utf-8") as f:
        template = Template(f.read())
    kw = {"tone": tone, "groups": group_commits(COMMITS)}
    if audience is not None:
        kw["audience"] = audience
    return template.render(**kw).strip()

p_formal = render_weekly("formal")   # 第一组：正式版（不传 audience，看 default 兜底）
print(f"\n{'=' * 56}\n【formal 版渲染全貌】\n{'=' * 56}")
print(p_formal)

# print(f"\n{'=' * 56}\n【三组参数渲染对比】\n{'=' * 56}")
# CASES = [("formal", None), ("casual", "团队同学"), ("customer", "重要客户")]
# for tone, audience in CASES:
#     p = render_weekly(tone, audience)
#     blanks = sum(1 for l in p.splitlines() if not l.strip())
#     style_line = [l for l in p.splitlines() if l.startswith("语气要求")][0]
#     receiver = [l for l in p.splitlines() if l.startswith("收件人")][0]
#     print(f"{tone:>10} ｜ {receiver[4:]} ｜ {style_line[5:20]}… ｜ {len(p)} 字 ｜ 空行 {blanks}")

# 活扣回收：第 15 课 examples_block 由 Python join 备料——for 化后模板自己织
EXAMPLES = [   # 原样搬运自 lesson43
    ("下单时一直报错，什么都买不了", ("订单", "bug", "高")),
    ("退款卡了一个星期还没到账", ("支付", "bug", "高")),
    ("希望支持指纹登录，每次输密码太麻烦", ("登录", "建议", "低")),
]

INLINE_EXAMPLES = Template(   # 小模板内联即可，不必落文件——落不落文件的工程判断
    "{% for text, (m, t, u) in examples %}"
    "输入：{{ text }}\n输出：模块={{ m }} 类型={{ t }} 紧急={{ u }}\n\n"
    "{% endfor %}"
)
old_way = "\n\n".join(f"输入：{text}\n输出：模块={m} 类型={t} 紧急={u}"
                      for text, (m, t, u) in EXAMPLES)
new_way = INLINE_EXAMPLES.render(examples=EXAMPLES).rstrip("\n")
print(f"\n【活扣回收】few-shot 示例区 for 化：渲染结果与 Python join 版逐字节一致 = {new_way == old_way}")

print(f"\n{'=' * 56}\n【真金白银：formal 版真实调用】\n{'=' * 56}")
prompt = render_weekly("formal")
r = client.chat([{"role": "user", "content": prompt}],
                scene="weekly-template", preset="fast", max_tokens=6000)
print(r.content)
missing = [label for label, _ in group_commits(COMMITS) if f"【{label}】" not in r.content]
n_groups = len(group_commits(COMMITS))
print(f"\n—— 验收：{f'{n_groups} 个组标题齐全 ✓' if not missing else f'缺失组标题：{missing}'}"
      f" ｜ 输入 {r.prompt_tokens} / 输出 {r.completion_tokens} token"
      f" ｜ {r.secs:.1f}s ｜ {r.cost:.6f} 元 ｜ finish={r.finish_reason}")