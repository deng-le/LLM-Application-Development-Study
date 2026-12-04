"""
任务描述三档实验 : 模糊 / 具体产物 / 带验收标准
                验收标准：让模型自我检查，保证质量
"""

from llmkit import LLMClient

client = LLMClient()

DOC_TEXT = """【订单系统 API v2 下线公告】

订单系统 API v2 将于 2026-11-30 23:59:59 正式停止服务。
v3 接口已于 2026-06-01 上线，文档见内部 wiki「orders-v3」。

主要变化：
1. 认证方式：v2 的 token 参数改为 v3 的 Authorization 请求头。
2. 分页：v2 的 page/page_size 参数改为 v3 的 cursor 游标分页，单页默认 50 条、最大 200 条。
3. 字段更名：order_status 改为 status，取值不变。
4. 新增能力：v3 支持幂等键 Idempotency-Key，创建订单建议携带。

迁移期支持：v3 上线起至 v2 下线前，两版并行运行。
灰度接入 v3 需联系平台组开通白名单。"""

print("本课素材：API v2 下线公告")
print(DOC_TEXT)

def ask(label, prompt):
    """
    实验台: 喂同一份素材, 换不同的提示词, 标签化打印输出和账单
    """
    r = client.chat(
        [{"role": "user", "content": prompt}],
        scene="five_elements", preset="fast", max_tokens=6000
    )
    print(f"\n{'=' * 60}")
    print(f"[{label}]")
    print('=' * 60)
    print(r.content)
    print(f"—— 输出 {r.completion_tokens} token ｜ {r.secs:.1f}s ｜ {r.cost:.6f} 元 ｜ finish={r.finish_reason}")
    return r

V1_VAGUE = "帮我总结一下这篇文档"

V2_CONCRETE = """从下面的文档中, 列出调用方必须完成的 3 项接口改造.
每项一行的格式: `改动点N: 从旧写法改成新写法`.
只列改造项, 不要复述公告背景."""

V3_STANDARD = """从下面的文档中, 列出调用方必须完成的 3 项接口改造.
每项一行的格式: `改动点N: 从旧写法改成新写法`.
只列改造项, 不要复述公告背景.

验收标准 (输出必须同时满足, 缺一即不合格)
1. 调用方读完你的输出后, 不看原文也能动手改代码.
2. 每行必须同时出现旧写法和新写法的字面值(参数名/请求头名原样保留英文)
3. 不超过3行, 不加任何解释性文字
"""

MATERIAL = "文档如下: \n" + DOC_TEXT

results = {}
for label, task in [("V1 模糊版", V1_VAGUE), ("V2 具体版", V2_CONCRETE), ("V3 验收版", V3_STANDARD)]:
    results[label] = ask(label, task + "\n\n" + MATERIAL)

print(f"\n{'=' * 56}")
print("【对比小结：按'能否直接用'打分】")
print("=" * 56)
print(f"{'版本':<10}{'输出行数':>8}{'输出token':>10}")
for label, r in results.items():
    print(f"{label:<10}{len(r.content.splitlines()):>8}{r.completion_tokens:>10}")
print()
print("人工打分（每项 0/1/2 分，填在纸上或表格里）：")
print("  1) 拿到输出能不能直接用，不用回看原文？")
print("  2) 照着输出能不能直接动手改代码？")
print("  3) 有没有多一个字的废话？")