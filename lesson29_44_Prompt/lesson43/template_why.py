"""第 15 课：为什么字符串拼接必须死——同一个工单分派 prompt，拼接版 vs Jinja2 模板版对账"""

from llmkit import LLMClient

client = LLMClient()

# 素材搬运：lesson34 的示例池前 3 条 + 测试集前 10 条（课堂演示够用，控制篇幅）
EXAMPLES = [
    ("下单时一直报错，什么都买不了", ("订单", "bug", "高")),
    ("退款卡了一个星期还没到账", ("支付", "bug", "高")),
    ("希望支持指纹登录，每次输密码太麻烦", ("登录", "建议", "低")),
]

FEEDBACKS = [
    ("结账页面白屏，怎么点都没反应", ("订单", "bug", "高")),
    ("微信支付一直转圈，钱扣了但订单没生成", ("支付", "bug", "高")),
    ("怎么申请开发票", ("订单", "咨询", "低")),
    ("登录验证码收不到，换手机号也不行", ("登录", "bug", "高")),
    ("快递显示已签收，但我没收到货", ("物流", "bug", "低")),
    ("优惠券用不了，提示已过期但我刚领的", ("支付", "bug", "高")),
    ("物流信息三天没更新", ("物流", "bug", "低")),
    ("怎么开通会员", ("支付", "咨询", "低")),
    ("建议快递到货前发提醒", ("物流", "建议", "低")),
    ("商品评价提交失败", ("订单", "bug", "低")),
]

MODULES = ["订单", "支付", "登录", "物流", "其他"]   # 与解析器共用一份白名单
FTYPES = ["bug", "咨询", "建议"]

print(f"素材就绪：示例 {len(EXAMPLES)} 条 + 待分派反馈 {len(FEEDBACKS)} 条（lesson34 搬运子集）")

def build_prompt_bad(strict=True):
    """反面教材：第 06 课 build_prompt 的"线上迭代三周版"——功能没变，五宗罪齐了"""
    MODULES_CN = "订单 / 支付 / 登录 / 物流 / 其他"   # 罪三：白名单硬编码在函数里，别处要用只能复制
    # TODO: 周报生成任务要类似格式，先复制这个函数改 —— 前任留
    rules = []
    rules.append("- \"会员\"\"优惠券\"相关一律归入" + "支付模块")   # 罪一：转义地狱 + 拼接手术痕迹
    rules.append("- 只影响物流进度、不阻断交易的反馈，紧急程度记为低")
    header = (f"你是电商 App 的客服工单分派助手。请对下面每条用户反馈抽取三个字段。\n"   # 罪四：六行文本
              f"\n"                                                                # 被 \n 和 f 前缀切成碎末
              f"字段与取值：\n"
              f"- 模块：{MODULES_CN}\n"
              f"- 类型：bug / 咨询 / 建议\n"
              f"- 紧急：高 / 低")
    if strict:                                       # 罪二：语气开关埋在代码里，换个语气要改源码
        req = "要求：严格按输出格式作答，不要输出任何多余内容。"
    else:
        req = "要求：尽量按输出格式作答，允许在末尾附一句备注。"
    demo = []                                        # 罪二：示例区靠循环现场织
    for text, (m, t, u) in EXAMPLES:
        demo.append("输入：" + text + "\n输出：模块=" + m + " 类型=" + t + " 紧急=" + u)
    lines = []                                       # 罪五：想给"拼装结果"写个回归测试？无从下手
    for i, (text, _) in enumerate(FEEDBACKS, 1):
        lines.append(f"{i}. {text}")
    parts = [header,
             "判定规则：\n" + "\n".join(rules),
             req,
             "示例：\n\n" + "\n\n".join(demo),
             "反馈列表：\n" + "\n".join(lines),
             "对每条反馈，按\"序号. 模块=xx 类型=xx 紧急=xx\"的格式逐行输出。"]
    return "\n\n".join(parts)

p_bad = build_prompt_bad()   # 病理切片：把拼接版拼出来的完整 prompt 摆上手术台
print(f"\n{'=' * 56}\n【拼接版拼出的 prompt 全貌】\n{'=' * 56}")
print(p_bad)

from jinja2 import Template   # 事实标准模板引擎：Flask/Ansible/dbt 同款，语法一学多处用

STYLE_STRICT = "要求：严格按输出格式作答，不要输出任何多余内容。"
STYLE_RELAXED = "要求：尽量按输出格式作答，允许在末尾附一句备注。"


def build_prompt_good(strict=True, template_path="ticket_triage.j2"):
    """模板版：静态文本全在 .j2 文件里；Python 只负责备料——数据与文案分家"""
    with open(template_path, encoding="utf-8") as f:   # 模板与代码分离：改文案不用动 .py
        template = Template(f.read())
    style_rule = (STYLE_STRICT if strict else STYLE_RELAXED)   # 语气句先留 Python 侧（第 16 课搬进模板）
    examples_block = "\n\n".join(f"输入：{text}\n输出：模块={m} 类型={t} 紧急={u}"
                                 for text, (m, t, u) in EXAMPLES)
    feedbacks_block = "\n".join(f"{i}. {text}" for i, (text, _) in enumerate(FEEDBACKS, 1))
    return template.render(modules=" / ".join(MODULES),
                           ftypes=" / ".join(FTYPES),
                           urgencies="高 / 低",
                           style_rule=style_rule,
                           examples_block=examples_block,
                           feedbacks_block=feedbacks_block).rstrip("\n")

p_good = build_prompt_good()
p_relaxed = build_prompt_good(strict=False)

print(f"\n{'=' * 56}\n【重构对账】\n{'=' * 56}")
print(f"拼接版 {len(p_bad)} 字 ｜ 模板版 {len(p_good)} 字")
assert p_bad == p_good, "两版渲染结果不一致——重构改变了模型将看到的内容！"
print("逐字节一致 ✓——模型将收到的 prompt 没有变，重构是安全的")
relaxed_diff = [l for l in p_relaxed.splitlines() if l not in p_bad.splitlines()]
print(f"语气切换（strict=False）：只动了 1 行——{relaxed_diff[0]}")
print("—— 拼接版要动 if/else 分支；模板版只是换了个入参")

print(f"\n{'=' * 56}\n【真金白银：模型视角两版对账】\n{'=' * 56}")
COSTS = []
for name, prompt in [("拼接版", p_bad), ("模板版", p_good)]:
    r = client.chat([{"role": "user", "content": prompt}],
                    scene="template-why", preset="extraction", max_tokens=6000)
    COSTS.append(r.cost)
    print(f"\n—— {name}：输入 {r.prompt_tokens} / 输出 {r.completion_tokens} token"
          f" ｜ {r.secs:.1f}s ｜ {r.cost:.6f} 元 ｜ finish={r.finish_reason}")
    print(r.content[:280])

print(f"\n两版输入 token 一致 = 模型视角无法区分；本课 2 次调用共 {sum(COSTS):.4f} 元")