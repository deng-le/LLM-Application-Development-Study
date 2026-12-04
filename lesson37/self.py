"""
AI 自己检查自己
自检通常 1-2 轮
"""

"""自检实验：技术方案评审意见，0 轮自检 vs 1 轮（生成→清单自评→修订），对比质量与成本"""

from llmkit import LLMClient

client = LLMClient()

PROPOSAL = """# 订单系统异步化改造方案

## 背景
当前订单创建走同步调用，大促峰值期下单接口 P99 达 2.8 秒，超时率 3%，需要改造。

## 方案
1. 引入消息队列，订单创建改为异步：下单接口只做参数校验和订单落库，库存扣减、优惠券核销、通知发送全部交给 MQ 消费者处理。
2. 消费者服务单独部署 2 个实例消费订单消息，处理成功后更新订单状态。
3. 上线方式：新版一次性全量切换，切换后观察一周，有问题再改。

## 预期收益
下单接口 P99 预计降至 300ms 以内，超时率降至 0.5% 以下。"""

CHECKLIST = [   # 审稿清单：评审一份"引入 MQ 的改造方案"必须覆盖的四个角度
    "清单1：新引入的 MQ 与消费者自身的故障预案（挂了/丢消息怎么办），意见是否指出？",
    "清单2：上线方式的风险（全量切换无灰度、无回滚路径），意见是否指出？",
    "清单3：峰值容量与消息积压的估算缺失，意见是否要求补充？",
    "清单4：异步后的数据一致性（消息丢失、重复消费的幂等处理），意见是否提及？",
]

MINES = {   # 雷点关键词：方案埋的四个坑，评审意见命中任一同组词算覆盖
    "容灾": ["故障", "单点", "容灾", "降级", "兜底", "高可用", "可用性"],
    "回滚": ["回滚", "灰度"],
    "容量": ["容量", "峰值", "积压", "扩容", "吞吐"],
    "一致性": ["幂等", "重复消费", "一致性", "丢失", "至少一次", "对账"],
}

print("素材就绪：技术方案 1 份（埋 4 个坑：容灾/回滚/容量/一致性）（纯本地打印，零费用）")
print("审稿清单：")
for c in CHECKLIST:
    print(" ", c)

def build_draft():
    """初稿 prompt：资深架构师评审——限制条数（意见太多没人看），逼出真实取舍"""
    return f"""你是资深后端架构师，评审下面的技术改造方案。

输出格式：
## 主要问题
- 每条格式：[风险点] 问题描述 ｜ 修改建议
- 最多 3 条，只提你认为最关键的问题
## 修订建议汇总
- 最多 3 条，按优先级排序

约束：只提方案文本中真实存在的问题，不脑补方案没写的业务背景；不加开场白。

方案如下：
{PROPOSAL}"""


def build_review(draft):
    """自评 prompt：审稿人视角，拿清单逐条检查初稿（只判过/不过，不重写）"""
    return f"""你是评审意见的审稿人——注意，你不是这条意见的作者，你的职责是挑它的漏。

对照清单逐条检查下面的评审意见初稿：
{chr(10).join(CHECKLIST)}

输出格式：每条一行"清单N：通过 ｜ 理由一句话"或"清单N：未通过 ｜ 缺了什么"；
最后一行"补充建议：一句话"（若全部通过则写"无"）。

评审意见初稿：
{draft}"""


def build_revise(draft, review):
    """修订 prompt：作者视角，按审稿结果修订初稿"""
    return f"""你是评审意见的作者。审稿人刚检查了你的初稿，请修订：

要求：初稿中审稿人判"通过"的部分保留；判"未通过"的按其指出的缺口补充修正；
输出修订后的完整评审意见，格式与初稿相同；不加开场白，不解释你改了什么。

审稿结果：
{review}

评审意见初稿：
{draft}"""

def hits(text):
    """统计雷点覆盖：4 个坑各命中与否"""
    got = []
    for mine, words in MINES.items():
        got.append((mine, any(w in text for w in words)))
    return got


def ask(label, prompt, show=False):
    """实验台老三样：调用、打印、回执"""
    r = client.chat([{"role": "user", "content": prompt}],
                    scene="self-review", preset="fast", max_tokens=8000)
    if show:
        print(f"\n-----【{label}】-----")
        print(r.content)
        print(f"-----（输出 {r.completion_tokens} token ｜ {r.secs:.1f}s ｜ finish={r.finish_reason}）")
    return r


def run_once(rounds, show=False):
    """跑一遍完整流程：生成初稿 →（自评 → 修订）× rounds 轮"""
    draft = ask("初稿", build_draft(), show=show)
    cur, tokens, secs = draft, draft.completion_tokens, draft.secs
    for k in range(1, rounds + 1):
        review = ask(f"第{k}轮自评", build_review(cur.content), show=show)
        cur = ask(f"第{k}轮修订", build_revise(cur.content, review.content), show=show)
        tokens += review.completion_tokens + cur.completion_tokens
        secs += review.secs + cur.secs
    return draft, cur, tokens, secs


def fmt_hits(hs):
    return " ｜ ".join(f"{m} {'✓' if ok else '✗'}" for m, ok in hs)

REPEATS = 3
stats = {}
for rounds in [0, 1]:   # 0 轮 ×3 跑（3 次调用）+ 1 轮 ×3 跑（9 次调用）= 12 次，约 0.5 元
    scores = []
    print(f"\n{'=' * 56}\n【自检 {rounds} 轮 ｜ 各 {REPEATS} 跑】\n{'=' * 56}")
    for k in range(1, REPEATS + 1):
        draft, final, tokens, secs = run_once(rounds, show=(k == 1))
        d_h, f_h = hits(draft.content), hits(final.content)
        d_n, f_n = sum(ok for _, ok in d_h), sum(ok for _, ok in f_h)
        scores.append((d_n, f_n, tokens, secs))
        print(f"—— 第{k}跑：初稿命中 {d_n}/4 → 终稿命中 {f_n}/4"
              f" ｜ 输出合计 {tokens} token ｜ {secs:.0f}s")
        if k == 1:
            print(f"   终稿雷点：{fmt_hits(f_h)}")
    stats[rounds] = scores

print(f"\n{'=' * 56}\n【自检收益对比（{REPEATS} 跑均值）】\n{'=' * 56}")
for rounds, scores in stats.items():
    d_avg = sum(s[0] for s in scores) / len(scores)
    f_avg = sum(s[1] for s in scores) / len(scores)
    t_avg = sum(s[2] for s in scores) / len(scores)
    print(f"  自检 {rounds} 轮：终稿命中均值 {f_avg:.1f}/4（初稿 {d_avg:.1f}）"
          f" ｜ 输出 token 均值 {t_avg:.0f}")
r0, r1 = stats[0], stats[1]
gain = sum(s[1] for s in r1) / len(r1) - sum(s[1] for s in r0) / len(r0)
cost = (sum(s[2] for s in r1) / len(r1)) / (sum(s[2] for s in r0) / len(r0))
print(f"\n自检 1 轮的账：命中 {gain:+.1f} 个雷点，代价 token ×{cost:.1f}")
print("人工验收三问（对照首跑的初稿与终稿文本）：")
print("  1) 终稿补上的意见，是清单点出的真缺口，还是凑数的车轱辘话？")
print("  2) 修订有没有把初稿里本来对的意见改坏？")
print("  3) 这份终稿能不能直接贴进评审会，不用人再整理？")
print("\n轮数纪律：自检通常 1-2 轮封顶——第 2 轮自评大多全'通过'（自我偏好），")
print("再多轮不涨质量只涨 token，还可能把意见改成清单复读机")