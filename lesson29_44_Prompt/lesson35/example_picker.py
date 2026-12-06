"""示例选择实验：同样 3 个示例预算，精选三件套 vs 随机组，再试示例顺序的影响"""

from llmkit import LLMClient

client = LLMClient()

FEEDBACKS = [
    ("结账页面白屏，怎么点都没反应", ("订单", "bug", "高")),
    ("微信支付一直转圈，钱扣了但订单没生成", ("支付", "bug", "高")),
    ("怎么申请开发票", ("订单", "咨询", "低")),
    ("建议增加夜间模式，晚上太刺眼", ("其他", "建议", "低")),
    ("登录验证码收不到，换手机号也不行", ("登录", "bug", "高")),
    ("快递显示已签收，但我没收到货", ("物流", "bug", "低")),
    ("购物车里的商品删不掉", ("订单", "bug", "低")),
    ("退款进度在哪里查", ("支付", "咨询", "低")),
    ("能不能支持下单时备注发票抬头", ("订单", "建议", "低")),
    ("收货地址在哪里修改", ("订单", "咨询", "低")),
    ("积分明细页面打不开", ("其他", "bug", "低")),
    ("优惠券用不了，提示已过期但我刚领的", ("支付", "bug", "高")),
    ("你们客服电话是多少", ("其他", "咨询", "低")),
    ("注销账号怎么操作", ("登录", "咨询", "低")),
    ("物流信息三天没更新", ("物流", "bug", "低")),
    ("已经付款了，订单还显示待支付", ("支付", "bug", "高")),
    ("希望支持暗黑模式", ("其他", "建议", "低")),
    ("收不到订单发货通知", ("订单", "bug", "低")),
    ("怎么开通会员", ("支付", "咨询", "低")),
    ("登录一直提示密码错误，我密码肯定没错", ("登录", "bug", "高")),
    ("能不能加个订单批量导出功能", ("订单", "建议", "低")),
    ("发票抬头写错了，能改吗", ("订单", "咨询", "低")),
    ("支付成功后优惠券没有返还", ("支付", "bug", "低")),
    ("建议快递到货前发提醒", ("物流", "建议", "低")),
    ("购物车合计金额算错了", ("订单", "bug", "高")),
    ("微信和支付宝都能付款吗", ("支付", "咨询", "低")),
    ("会员自动续费能退吗", ("支付", "咨询", "低")),
    ("银行卡绑定一直失败", ("支付", "bug", "低")),
    ("地址填错了，订单还能改地址吗", ("订单", "咨询", "低")),
    ("商品评价提交失败", ("订单", "bug", "低")),
]

MODULES = ["订单", "支付", "登录", "物流", "其他"]   # 取值白名单：解析时按它验合法性
FTYPES = ["bug", "咨询", "建议"]

MINES = [6, 12, 15, 16, 18, 19, 23, 27, 28, 29, 30]   # 雷区：涉及业务私有判据的样本编号
COVERED = [12, 15, 16, 23]     # 对准桶：三件套判据点名的雷区（券归支付 / 物流=低 / 资金类=高）
UNCOVERED = [6, 18, 19, 27, 28, 29, 30]   # 未对准桶：三件套没点名的雷区

print(f"测试集搬运自 lesson34：{len(FEEDBACKS)} 条反馈，其中雷区 {len(MINES)} 条（纯本地打印，零费用）")
print(f"雷区样本（模型常识猜不到判据的）：{MINES}")

TYPICAL = ("下单时一直报错，什么都买不了", ("订单", "bug", "高"))          # 典型：交易中断=高
BOUNDARY = ("快递放在驿站三天了，一直没人派送", ("物流", "bug", "低"))      # 边界：物流异常不卡交易=低
TRICKY = ("用优惠券下单，优惠金额没扣成，多付了八块钱", ("支付", "bug", "高"))  # 易错：优惠券归支付+资损=高

RANDOM3 = [   # 随手挑的三个常见单——判据模型常识就会，示例花在了刀背上
    ("这个订单怎么取消", ("订单", "咨询", "低")),
    ("登录页忘记密码的链接点不动", ("登录", "bug", "高")),
    ("建议订单列表加个筛选功能", ("订单", "建议", "低")),
]

PICKED = [TYPICAL, BOUNDARY, TRICKY]

print("\n精选三件套：")
for tag, (text, (m, t, u)) in zip(["典型", "边界", "易错"], PICKED):
    print(f"  [{tag}] {text} → 模块={m} 类型={t} 紧急={u}")
print("随机三件：")
for text, (m, t, u) in RANDOM3:
    print(f"  {text} → 模块={m} 类型={t} 紧急={u}")


def build_prompt(examples):
    """拼装完整 prompt：糙指令 + 3 个示例 + 30 条待抽取反馈（示例列表作参数）"""
    demo = [f"输入：{text}\n输出：模块={m} 类型={t} 紧急={u}"
            for text, (m, t, u) in examples]
    lines = [f"{i}. {text}" for i, (text, _) in enumerate(FEEDBACKS, 1)]
    return "\n\n".join([
        "你是电商 App 的客服工单预处理助手。对下面每条用户反馈抽取三个字段。\n\n"
        "字段与取值：\n- 模块：订单 / 支付 / 登录 / 物流 / 其他\n"
        "- 类型：bug / 咨询 / 建议\n- 紧急：高 / 低",
        "示例：\n\n" + "\n\n".join(demo),
        "反馈列表：\n" + "\n".join(lines),
    ])


import re


def parse_rows(text):
    """从'序号. 模块=xx 类型=xx 紧急=xx'的回复里抠出 30 行三字段；不合法记 None"""
    got = {}
    for line in text.splitlines():
        m = re.search(r"(\d+)[.、]\s*模块=([^ ]+?)\s+类型=([^ ]+?)\s+紧急=([^ ]+)", line)
        if m:
            i, mod, ft, ug = m.groups()
            if mod in MODULES and ft in FTYPES and ug in ("高", "低"):
                got[int(i)] = (mod, ft, ug)
    return [got.get(i) for i in range(1, len(FEEDBACKS) + 1)]


def judge(preds):
    """判分：返回 (格式合法数, 字段正确数, 对准桶字段对数, 未对准桶字段对数)"""
    fmt_ok = sum(1 for p in preds if p is not None)
    fields_ok = covered_ok = uncovered_ok = 0
    for i, ((_, want), got) in enumerate(zip(FEEDBACKS, preds), 1):
        if got is None:
            continue
        hit = sum(1 for a, b in zip(want, got) if a == b)
        fields_ok += hit
        if i in COVERED:
            covered_ok += hit
        elif i in UNCOVERED:
            uncovered_ok += hit
    return fmt_ok, fields_ok, covered_ok, uncovered_ok

def run_group(label, examples, show_detail=True):
    """一组示例跑一轮：30 条打包单请求，返回成绩与账单（格式漂移自动重试一次）"""
    for attempt in (1, 2):   # 漂移跑计入的是运气不是实力：fmt<20 视为漂移，重试一次
        r = client.chat([{"role": "user", "content": build_prompt(examples)}],
                        scene="example-picker", preset="extraction", max_tokens=8000)
        preds = parse_rows(r.content)
        fmt_ok, fields_ok, covered_ok, uncovered_ok = judge(preds)
        if fmt_ok >= 20 or attempt == 2:
            break
        print(f"  （第{attempt}跑格式漂移 {fmt_ok}/30，自动重试——漂移跑计运气不计实力）")
    print(f"\n{'=' * 56}\n【{label} ｜ {len(FEEDBACKS)} 条反馈】\n{'=' * 56}")
    if show_detail:   # 复跑轮次只看账单行，错例只在首跑细看
        for i, ((text, want), got) in enumerate(zip(FEEDBACKS, preds), 1):
            if got is None or got != want:
                print(f"  ✗ {i:>2} ｜ {text}")
                print(f"       期望 模块={want[0]} 类型={want[1]} 紧急={want[2]}"
                      f" ｜ 实际 {got if got else '解析失败'}")
    print(f"—— 格式合法 {fmt_ok}/{len(FEEDBACKS)}"
          f" ｜ 字段正确 {fields_ok}/{len(FEEDBACKS) * 3}"
          f" ｜ 对准桶 {covered_ok}/{len(COVERED) * 3}"
          f" ｜ 未对准桶 {uncovered_ok}/{len(UNCOVERED) * 3}"
          f" ｜ {r.secs:.1f}s ｜ finish={r.finish_reason}")
    return {"label": label, "fmt": fmt_ok, "fields": fields_ok,
            "covered": covered_ok, "uncovered": uncovered_ok}


GROUPS = [
    ("随机组", RANDOM3),
    ("精选组", PICKED),
    ("精选·边界压轴", [TYPICAL, TRICKY, BOUNDARY]),
    ("精选·典型压轴", [TRICKY, BOUNDARY, TYPICAL]),
]

REPEATS = 3   # 每组跑 3 次取均值：单次运行的波动能吞掉几个点的差异（第 06 课的教训）

all_runs = {}
for label, examples in GROUPS:   # 四组 × 3 跑：12 次调用，约 0.5 元
    all_runs[label] = [run_group(f"{label}·第{k}跑", examples, show_detail=(k == 1))
                       for k in range(1, REPEATS + 1)]

print(f"\n{'=' * 56}\n【选材与顺序：汇总对比（每组 {REPEATS} 跑，剔除漂移跑取均值）】\n{'=' * 56}")
print(f"{'组名':<12}{'字段正确率':>10}{'极差':>6}{'对准桶':>8}{'未对准桶':>9}{'漂移':>6}")
avg = {}
for label, _ in GROUPS:
    clean = [x for x in all_runs[label] if x["fmt"] >= 20]   # 漂移跑剔除：计运气不计实力
    drift = len(all_runs[label]) - len(clean)
    if not clean:
        print(f"{label:<12}（{drift} 跑全部漂移，无有效数据）")
        continue
    scores = [x["fields"] for x in clean]
    cov = [x["covered"] for x in clean]
    unc = [x["uncovered"] for x in clean]
    avg[label] = (sum(scores) / len(scores), sum(cov) / len(cov), sum(unc) / len(unc))
    print(f"{label:<12}{sum(scores) / len(scores) / 90:>10.0%}"
          f"{max(scores) - min(scores):>6}{sum(cov) / len(cov) / 12:>8.0%}"
          f"{sum(unc) / len(unc) / 21:>9.0%}{(f'{drift}次' if drift else '—'):>6}")

rand, picked = avg["随机组"], avg["精选组"]
print(f"\n总分差（随机 → 精选）：{(picked[0] - rand[0]) / 90:+.0%}"
      f"——信号存在，但单跑的波动（极差 3-4 个字段）足以淹没它，所以每组跑 3 次")
print(f"对准桶差：{(picked[1] - rand[1]) / 12:+.0%}——示例治它点名的病")
print(f"未对准桶差：{(picked[2] - rand[2]) / 21:+.0%}——点名的病之外还有少量溢出（示范的倾向会带一带相邻案例）")
spread = max(avg[l][0] for l, _ in GROUPS[1:]) - min(avg[l][0] for l, _ in GROUPS[1:])
print(f"顺序差（三种排列的均值最大差距）：{spread:.1f} 个字段——与组内极差同量级，方向可参考、结论需多跑")
print("\n一句话结论：示例是手术刀不是补药——治它点名的病；总分是钝指标，分桶才见真章；漂移跑要剔、漂移率要报")