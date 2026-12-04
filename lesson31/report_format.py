"""版式控制实验：弱约束 vs 模板示意，程序化格式"""
import json
from llmkit import LLMClient

client = LLMClient()

WEEK_NOTES = """- 支付回调验签 bug 修复上线，撤掉了临时的人工重发脚本
- 帮新人小王过了 oncall 流程，写了 5 页交接文档
- 订单导出接口慢查询优化：4.2s 降到 380ms
- 和平台组对了 v3 灰度白名单的事，卡在他们的排期上
- 周四凌晨发布，回滚一次（配置漏发），二次发布成功
- 支付成功率 98.1%（上周 97.2%）
- 客服反馈 3 起重复扣款投诉，已定位是回调重试风暴，下周修
- 读完《Designing Data-Intensive Applications》第 5、6 章
- 导出接口上线后每天被调 1.2 万次，零告警"""

print("本课素材：本周工作流水 9 条")
# print(WEEK_NOTES)

def ask(label, prompt, preset="fast"):
    """
    实验台: 喂同一份素材, 换不同的提示词, 标签化打印输出和账单
    """
    r = client.chat(
        [{"role": "user", "content": prompt}],
        scene="five_elements", preset=preset, max_tokens=6000
    )
    print(f"\n{'=' * 60}")
    print(f"[{label}]")
    print('=' * 60)
    print(r.content)
    print(f"—— 输出 {r.completion_tokens} token ｜ {r.secs:.1f}s ｜ {r.cost:.6f} 元 ｜ finish={r.finish_reason}")
    return r

weak_prompt = "帮我把这些工作整理成周报: \n" + WEEK_NOTES

r_weak = ask("弱约束版的整理周报", weak_prompt)
print(json.dumps(r_weak.model_dump(), indent=2, ensure_ascii=False))


REPORT_TEMPLATE = """输出必须严格套用下面的模板, 五个标题一字不改、顺序不变、不增不减段落:

## 本周进展
- 最多 4 条, 每条 = 做什么 + 结果/数据

## 数据亮点
- 最多 2 条, 只放能用数字说话的事

## 问题与风险
- 最多 2 条, 格式: [风险点] 影响与对策

## 下周计划
- 最多 3 条

## 需要的支持
- 没有就写"无"

不要输出模板本身, 输出套用模板后的内容; 不要开场白和结束语"""

strong_prompt = ("你是一名后端工程师, 把下面的工作流水整理成给上级看的周报. \n\n" + "工作流水: \n" + WEEK_NOTES + "\n\n" + REPORT_TEMPLATE)


SECTIONS = ["## 本周进展", "## 数据亮点", "## 问题与风险", "## 下周计划", "## 需要的支持"]
CAPS = {"## 本周进展": 4, "## 数据亮点": 2, "## 问题与风险": 2, "## 下周计划": 3, "## 需要的支持": 2}


def check_format(text):
    """格式体检：标题齐全 + 各段条数不超上限，返回问题清单（空列表 = 合格）"""
    problems = []
    for i, head in enumerate(SECTIONS):
        nxt = SECTIONS[i + 1] if i + 1 < len(SECTIONS) else None
        if head not in text:
            problems.append(f"缺标题：{head}")
            continue
        body = text.split(head, 1)[1]
        body = body.split(nxt, 1)[0] if nxt else body
        bullets = [ln for ln in body.splitlines() if ln.strip().startswith(("-", "*"))]
        if len(bullets) > CAPS[head]:
            problems.append(f"{head} 条数超限：{len(bullets)} > {CAPS[head]}")
    return problems


# passes = 0
# for i in range(1, 4):
#     print(f"\n———— 模板示意版 第 {i}/3 次运行 ————")
#     r = ask(f"模板示意版 · 第 {i} 次", strong_prompt, preset="extraction")
#     issues = check_format(r.content)
#     if issues:
#         for p in issues:
#             print("  ✗", p)
#     else:
#         passes += 1
#         print("  ✓ 格式体检通过：五标题齐全，条数全部在上限内")
#
# print(f"\n{'=' * 56}")
# print(f"【稳定性小结】格式体检 {passes}/3 通过 —— 模板示意")
# print("=" * 56)