"""
Prompt五要素： 角色、任务、背景、约束、格式
生产环境 10行 服务日志示例
"""

from llmkit import LLMClient

client = LLMClient()

LOG_TEXT = """2026-08-12 10:02:11 INFO  auth-server 用户登录成功 uid=8823 ip=10.2.3.14
2026-08-12 10:02:14 WARN  auth-server 登录重试第 2 次 uid=8823 原因=验证码超时
2026-08-12 10:05:38 INFO  api-gateway /v2/orders 响应 200 耗时 132ms
2026-08-12 10:05:41 ERROR order-service 创建订单失败 uid=8823 原因=库存服务连接超时
2026-08-12 10:05:41 WARN  order-service 订单 20260912000541 已进入补偿队列 重试 1/3
2026-08-12 10:06:03 INFO  order-service 订单补偿成功 重试 2/3 耗时 21.9s
2026-08-12 10:11:27 ERROR payment-svc 微信支付回调验签失败 订单=20260912000541
2026-08-12 10:12:52 INFO  payment-svc 人工重发回调成功 订单=20260912000541
2026-08-12 10:14:05 WARN  api-gateway /v2/orders 平均耗时升至 890ms 近 5 分钟
2026-08-12 10:16:40 INFO  api-gateway /v2/orders 平均耗时回落至 150ms"""

print("生产环境 10行 服务日志:")
print(LOG_TEXT)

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
    return r

bare_prompt = "帮我把这份日志总结一下: \n" + LOG_TEXT
r_bare = ask("第1版 - 裸奔版", bare_prompt)



ROLE = "你是一个后端值班工程师, 负责电商系统的稳定性"

TASK = "任务: 诵读下面的服务日志, 梳理 10:02-10:17 期间发生了什么, 产出一份可贴进值班群的摘要"

CONTEXT = "背景: 日志来自生产环境, 涉及 auth-server / order-service / payment-svc / api-gateway 四个服务: 除日志外没有其他监控数据"

FORMAT = """输出格式(严格按以下三段, 不要增减段落):
## 事件摘要
(1-2句话, 只讲发生了什么)
## 问题清单
- 每行一条, 格式: [服务名] 问题描述
## 建议跟进
- 最多3条, 按优先级排序"""

CONSTRAINTS = "约束: 只依据日志内容, 不推测日志之外的原因; 不要开场白和结束语: 语言用中文"

rich_prompt = "\n\n".join([
    ROLE, TASK, CONTEXT,
    "日志如下：\n" + LOG_TEXT,
    FORMAT, CONSTRAINTS,
])
r_rich = ask("第 2 版 · 五要素版", rich_prompt)

print(f"\n{'=' * 56}")
print("【对比小结】")
print("=" * 56)
print(f"{'版本':<10}{'输入token':>10}{'输出token':>10}{'费用(元)':>12}")
for name, r in [("裸奔版", r_bare), ("五要素版", r_rich)]:
    print(f"{name:<10}{r.prompt_tokens:>10}{r.completion_tokens:>10}{r.cost:>12.6f}")
print()
print("人工验收三问：")
print("  1) 摘要是否只讲日志里的事实，没有脑补？")
print("  2) 问题定位是否带服务名，一眼知道找谁？")
print("  3) 输出能否原样贴进值班群，不用二次整理？")