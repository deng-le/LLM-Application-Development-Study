"""System/User 分工实验：技术文档翻译助手——大杂烩版 vs 分层版，再看 system 的持续作用
把“长期规则”和“当次任务”分开写，比全混在一起写更好用。
"""

from llmkit import LLMClient

client = LLMClient()

TECH_DOC = """新版订单导出功能说明

1. 支持按时间范围筛选，最长可导出近 90 天数据。
2. 单次导出上限 10 万行，超出请缩小时间范围后分批导出。
3. 导出任务异步执行，完成后通过站内信通知。
4. 大于 5 万行的任务在凌晨低峰期调度执行。"""

SYSTEM_BAD = f"""你是一名翻译助手，帮我把下面的功能说明从中文翻译成英文。
术语表：导出=export，站内信=in-app message，低峰期=off-peak hours。
输出为 Markdown，文档标题译为 "Order Export Guide"。
这一次先只翻译前两条，其余两条下次再说。

待翻译文档：
{TECH_DOC}"""

USER_BAD = "请翻译"


def show(messages, title):
    """结构清单：一条消息一行——谁在哪个位置、各带多少字"""
    print(f"{title}（共 {len(messages)} 条）：")
    for m in messages:
        print(f"  - {m['role']:<9} {len(m['content'])} 字")
#
#
# show([{"role": "system", "content": SYSTEM_BAD}, {"role": "user", "content": USER_BAD}],
#      "大杂烩版结构")

COSTS = []   # 每次调用的费用流水，收尾算总账


def ask(label, messages):
    """实验台：喂一组 messages，标签化打印输出与账单"""
    r = client.chat(messages, scene="system-split", preset="fast", max_tokens=6000)
    COSTS.append(r.cost)
    print(f"\n{'=' * 56}")
    print(f"【{label}】")
    print("=" * 56)
    print(r.content)
    print(f"—— 输入 {r.prompt_tokens} / 输出 {r.completion_tokens} token"
          f" ｜ {r.secs:.1f}s ｜ {r.cost:.6f} 元 ｜ finish={r.finish_reason}")
    return r


# r_bad = ask("大杂烩版 · 全塞 system",
#             [{"role": "system", "content": SYSTEM_BAD},
#              {"role": "user", "content": USER_BAD}])
#
SYSTEM_GOOD = """你是技术文档翻译助手。
能力边界：只做技术文档的中英互译与润色，其余请求拒绝。
行为规范：
- 术语在译文中首次出现时，于括号内保留原文；
- 数字、单位、代码、变量名原样保留，不换算、不改写；
- 只输出译文，不加解释、开场白与结束语。
输出语言：由用户当次指定；未指定时先询问方向。"""
#
# print(f"\n分层版 system 字数体检：{len(SYSTEM_GOOD)} 字（要求 ≤ 150）")
# show([{"role": "system", "content": SYSTEM_GOOD}], "分层版 system 结构")

USER_GOOD = f"""把下面的功能说明翻译成英文，只翻译前两条。
术语表：导出=export，站内信=in-app message，低峰期=off-peak hours。
#
# {TECH_DOC}"""
#
# r_good = ask("分层版 · 宪法 + 派工单",
#              [{"role": "system", "content": SYSTEM_GOOD},
#               {"role": "user", "content": USER_GOOD}])
#
# EN_TEXT = ("The retry policy has been updated: failed requests will be retried "
#            "up to 3 times with an exponential backoff starting at 2 seconds.")
# ROUGH_CN = "本次更新修复了若干已知问题，优化了系统性能，提升了用户体验。"
#
# ROUNDS = [
#     ("轮 1 · 中译英", f"把下面的功能说明翻译成英文：\n\n{TECH_DOC}"),
#     ("轮 2 · 英译中", f"把下面的更新说明翻译成中文：\n\n{EN_TEXT}"),
#     ("轮 3 · 中文润色", f"把下面这句技术公告润色得更专业，仍用中文：\n\n{ROUGH_CN}"),
# ]
#
# print("\n多轮三连发：system 一字不动，逐轮追加 user 与 assistant")
# messages = [{"role": "system", "content": SYSTEM_GOOD}]
# for label, u in ROUNDS:
#     messages.append({"role": "user", "content": u})
#     r = ask(f"{label}（messages 已 {len(messages)} 条）", messages)
#     messages.append({"role": "assistant", "content": r.content})   # 回填历史，下一轮才有记忆
#
# print(f"\n本课合计 {len(COSTS)} 次调用，费用 {sum(COSTS):.4f} 元——"
#       f"system 写一次，五处复用")

