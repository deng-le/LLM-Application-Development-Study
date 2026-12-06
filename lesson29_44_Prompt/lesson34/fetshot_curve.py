"""Few-shot
1. 大模型不需要“情感铺垫”，堆砌无关示例只会稀释指令、增加成本
2. 少样本提示（Few-shot）的核心作用是格式示范
3. 思考失控比示例贵 简单活儿别让它瞎琢磨
"""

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

# print(f"测试集就绪：{len(FEEDBACKS)} 条客服反馈（纯本地打印，零费用）")
# for m in MODULES:
#     n = sum(1 for _, (mod, _, _) in FEEDBACKS if mod == m)
#     print(f"  模块={m:<3} {n} 条", end="")
#     for t in FTYPES:
#         k = sum(1 for _, (mod, ft, _) in FEEDBACKS if mod == m and ft == t)
#         print(f" ｜ {t} {k}", end="")
#     print()

EXAMPLES = [
    ("下单时一直报错，什么都买不了", ("订单", "bug", "高")),
    ("退款卡了一个星期还没到账", ("支付", "bug", "高")),
    ("希望支持指纹登录，每次输密码太麻烦", ("登录", "建议", "低")),
    ("续费会员有折扣吗", ("支付", "咨询", "低")),
    ("修改昵称的头像上传失败", ("其他", "bug", "低")),
]

INSTRUCTION = """
你是电商 App 的客服工单预处理助手。对下面每条用户反馈抽取三个字段。

字段与取值：
- 模块：订单 / 支付 / 登录 / 物流 / 其他
- 类型：bug / 咨询 / 建议
- 紧急：高 / 低"""

# def build_prompt(n_shots):
#     """拼装完整 prompt：指令 + 前 n_shots 个示例 + 30 条待抽取反馈"""
#     parts = [INSTRUCTION]
#     if n_shots:
#         demo = [f"输入：{text}\n输出：模块={m} 类型={t} 紧急={u}"
#                 for text, (m, t, u) in EXAMPLES[:n_shots]]
#         parts.append("示例：\n\n" + "\n\n".join(demo))
#     lines = [f"{i}. {text}" for i, (text, _) in enumerate(FEEDBACKS, 1)]
#     parts.append("反馈列表：\n" + "\n".join(lines))
#     return "\n\n".join(parts)
#
#
# p0, p5 = build_prompt(0), build_prompt(5)
# print(f"\nprompt 长度对比（纯本地打印）：0 示例 {len(p0)} 字 ｜ 5 示例 {len(p5)} 字")
# print("—— 5 示例版开头预览：")
# print(p5.split("反馈列表：")[0][:400])

import re


# def parse_rows(text):
#     """从'序号. 模块=xx 类型=xx 紧急=xx'的回复里抠出 30 行三字段；不合法记 None"""
#     got = {}
#     for line in text.splitlines():
#         m = re.search(r"(\d+)[.、]\s*模块=([^ ]+?)\s+类型=([^ ]+?)\s+紧急=([^ ]+)", line)
#         if m:
#             i, mod, ft, ug = m.groups()
#             if mod in MODULES and ft in FTYPES and ug in ("高", "低"):
#                 got[int(i)] = (mod, ft, ug)
#     return [got.get(i) for i in range(1, len(FEEDBACKS) + 1)]
#
#
# def judge(preds):
#     """判分：格式合法率（行能抠出合法三字段）+ 字段正确率（抠错的字段记错）"""
#     fmt_ok = sum(1 for p in preds if p is not None)
#     fields_ok = 0
#     for (_, want), got in zip(FEEDBACKS, preds):
#         if got is not None:
#             fields_ok += sum(1 for a, b in zip(want, got) if a == b)
#     return fmt_ok, fields_ok
#
# def run_config(n_shots):
#     """一个示例配置跑一轮：30 条打包单请求，返回成绩与账单"""
#     r = client.chat([{"role": "user", "content": build_prompt(n_shots)}],
#                     scene="fewshot-curve", preset="extraction", max_tokens=8000)
#     preds = parse_rows(r.content)
#     fmt_ok, fields_ok = judge(preds)
#     print(f"\n{'=' * 56}\n【{n_shots}-shot ｜ {len(FEEDBACKS)} 条反馈】\n{'=' * 56}")
#     for i, ((text, want), got) in enumerate(zip(FEEDBACKS, preds), 1):
#         if got is None or got != want:
#             print(f"  ✗ {i:>2} ｜ {text}")
#             print(f"       期望 模块={want[0]} 类型={want[1]} 紧急={want[2]}"
#                   f" ｜ 实际 {got if got else '解析失败'}")
#     print(f"—— 格式合法 {fmt_ok}/{len(FEEDBACKS)}"
#           f" ｜ 字段正确 {fields_ok}/{len(FEEDBACKS) * 3}"
#           f" ｜ 输入 {r.prompt_tokens} token ｜ {r.secs:.1f}s"
#           f" ｜ {r.cost:.6f} 元 ｜ finish={r.finish_reason}")
#     return {"n": n_shots, "fmt": fmt_ok, "fields": fields_ok,
#             "prompt_tokens": r.prompt_tokens, "cost": r.cost}
#
#
# results = [run_config(n) for n in [0, 1, 3, 5]]   # 四配置连跑：示例数是唯一变量
#
# print(f"\n{'=' * 56}\n【收益曲线汇总】\n{'=' * 56}")
# print(f"{'配置':<8}{'格式合法率':>12}{'字段正确率':>12}{'输入token':>10}{'费用(元)':>12}")
# for x in results:
#     n = len(FEEDBACKS)
#     print(f"{x['n']}-shot{x['fmt'] / n:>11.0%}{x['fields'] / (n * 3):>12.0%}"
#           f"{x['prompt_tokens']:>10}{x['cost']:>12.6f}")
#
# print("\n两条曲线（█ 每格约 5%，一眼看形状）：")
# for x in results:
#     n = len(FEEDBACKS)
#     bar1 = "█" * round(x["fmt"] / n * 20)
#     bar2 = "█" * round(x["fields"] / (n * 3) * 20)
#     print(f"  {x['n']}-shot 格式 {bar1:<20} {x['fmt'] / n:>4.0%}   字段 {bar2:<20} {x['fields'] / (n * 3):>4.0%}")
#
# print("\n边际收益（每一步的字段正确率增量）：")
# for a, b in zip(results, results[1:]):
#     gain = (b["fields"] - a["fields"]) / (len(FEEDBACKS) * 3)
#     print(f"  {a['n']}→{b['n']} 示例：字段正确率 {gain:+.0%}"
#           f"（输入 +{b['prompt_tokens'] - a['prompt_tokens']} token/次）")
#
# print(f"\n示例的 token 成本账（按输入价 2 元/百万 token）：")
# per_shot = (results[-1]["prompt_tokens"] - results[0]["prompt_tokens"]) / results[-1]["n"]
# print(f"  每个示例常驻约 {per_shot:.0f} token；5 个示例 = +{results[-1]['prompt_tokens'] - results[0]['prompt_tokens']} token/次")
# print(f"  单次调用多花 {(results[-1]['prompt_tokens'] - results[0]['prompt_tokens']) * 2 / 1e6:.6f} 元——白菜价")
# print(f"  但日调用 10 万次 = +{(results[-1]['prompt_tokens'] - results[0]['prompt_tokens']) * 100000 * 2 / 1e6:.0f} 元/天——规模上要算账")
#
