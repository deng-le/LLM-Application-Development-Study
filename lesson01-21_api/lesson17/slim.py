"""
成本优化：
    输入  砍冗余system/去重复上下文/压缩长文档
    输出  约束长度/结构化短输出/反废话指令
    模型   简单任务换轻量模型
"""

import os                                  # 读环境变量
import time                                # 掐表：优化前后的耗时也是账
from dotenv import load_dotenv             # 加载 .env 的老朋友
from openai import OpenAI                  # 通用兼容协议客户端

load_dotenv()                              # 从 lesson17/.env 加载 Key
api_key = os.getenv("DEEPSEEK_API_KEY")    # 取出 Key
print("Key 前 6 位：", api_key[:6] + "***") # 老规矩：只露前 6 位

client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")  # 同一家门口，同一把套路

PRICE_TABLE = {                            # 价目表从 lesson16 原样搬来（示例价，以平台当日为准）
    "deepseek-flash": {"input": 2.0, "output": 8.0, "cache_hit": 0.2},
    "deepseek-v4-pro": {"input": 4.0, "output": 16.0, "cache_hit": 0.4},
}

def cost_calc(usage, model, cache_hit_tokens=0):
    """从 usage 算出人民币（第 15 课原样搬来——这套账已经是第三次搬家了）"""
    price = PRICE_TABLE[model]
    hit = cache_hit_tokens
    miss = usage.prompt_tokens - hit
    cost = (miss * price["input"] + hit * price["cache_hit"]
            + usage.completion_tokens * price["output"]) / 1_000_000
    return cost

FAT_SYSTEM = """你是一家互联网公司的资深客服主管，拥有十年客户服务经验，精通各类
客户问题的分类与处理流程，工作认真负责，深受同事和客户的好评。你的任务是对用户
反馈进行摘要，摘要质量将直接影响后续工单的处理效率。请务必牢记以下工作规范：
一、摘要必须准确反映用户原始意思，不能添油加醋，也不能遗漏任何关键信息。
二、摘要应当简洁明了，用最少的字数表达最完整的意思，避免冗长和啰嗦。
三、摘要中涉及产品功能时，请使用规范的产品名称，不要使用口语化的表达。
四、请注意用户反馈中的情感倾向，如果用户明显不满，请在摘要中有所体现。
五、摘要完成后请自行检查一遍是否存在错别字，确保输出内容的专业性。
六、你的摘要将被下游的自动化工单系统读取，请务必保持格式的规范统一。
七、如果反馈中出现订单号、手机号等敏感个人信息，请不要写入摘要。
以上就是全部工作规范，请在每一次任务中严格遵守，祝你工作顺利！"""

SLIM_SYSTEM = """客服摘要规则：一句话概括问题与用户情绪；保留产品名和关键数字；
不写入订单号、手机号；直接输出摘要，不要任何解释。"""

USER = "请摘要这条用户反馈：App 更新到 3.2.1 版本后，订单列表一直转圈加载不出来，退回旧版本就正常。订单号 202609130001，手机号 138****6666，用户很着急。"

records = []                                # 对账表的数据源

def call_variant(label, model, system, extra_rule=None, max_tokens=None):
    """优化实验台：同一任务一次只动一处刀——输入/输出/费用/耗时四个数见真章"""
    user = USER + (extra_rule or "")        # 输出约束拼在问题后面
    kwargs = {}                             # 可选参数空位
    if max_tokens:
        kwargs["max_tokens"] = max_tokens   # 输出刹车：第 06 课的 max_tokens
    t0 = time.perf_counter()
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "system", "content": system},
                  {"role": "user", "content": user}],
        temperature=0,
        **kwargs,
    )
    secs = time.perf_counter() - t0
    cost = cost_calc(resp.usage, model)
    text = resp.choices[0].message.content.strip()
    records.append({"label": label, "prompt": resp.usage.prompt_tokens,
                    "completion": resp.usage.completion_tokens,
                    "cost": cost, "secs": secs})
    print(f"[{label}] {model}")
    print(f"  输入 {resp.usage.prompt_tokens} / 输出 {resp.usage.completion_tokens} token ｜ {cost:.6f} 元 ｜ {secs:.1f}s")
    print(f"  ↳ {text}")

print("【v0】 胖system + 放飞输出 + v4-pro 干摘要")
call_variant("v0 基线", "deepseek-v4-pro", FAT_SYSTEM)

print()
print("【v1 输入侧】任务、模型都不动，只把 system 换成瘦版")
call_variant("v1 瘦输入", "deepseek-v4-pro", SLIM_SYSTEM)

SHORT_RULE = "\n只输出一句话摘要（不超过 30 字），不要输出任何解释和前缀。"

print()
print("【v2 输出侧】给输出立规矩：先只加指令，不踩刹车（v4-pro 思考也吃输出额度）")
call_variant("v2 约输出", "deepseek-v4-pro", SLIM_SYSTEM, extra_rule=SHORT_RULE)

print()
print("【v3 模型侧】规矩全保留，v4-pro 换 flash")
call_variant("v3 换轻量", "deepseek-flash", SLIM_SYSTEM,
             extra_rule=SHORT_RULE, max_tokens=60)

print()
print("===== 优化前后对账 =====")
base = records[0]                           # 基线：所有降幅都跟它比
for r in records:
    drop = (base["cost"] - r["cost"]) / base["cost"] * 100
    print(f"{r['label']:<8} 输入 {r['prompt']:>3} ｜ 输出 {r['completion']:>3} ｜ "
          f"{r['cost']:.6f} 元 ｜ {r['secs']:>4.1f}s ｜ 费用较基线降 {drop:>3.0f}%")