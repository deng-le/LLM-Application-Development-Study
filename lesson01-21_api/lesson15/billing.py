"""
测试 token 花费
"""
import os                                  # 读环境变量
from dotenv import load_dotenv             # 加载 .env 的老朋友
from openai import OpenAI                  # 通用兼容协议客户端

load_dotenv()                              # 从 lesson15/.env 加载 Key
api_key = os.getenv("DEEPSEEK_API_KEY")    # 取出 Key
print("Key 前 6 位：", api_key[:6] + "***") # 老规矩：只露前 6 位

client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")  # 同一家门口，同一把套路

PRICE_TABLE = {                            # 价目表：元/百万 token——数字为教学示例，以平台当日价目为准
    "deepseek-flash": {"input": 2.0, "output": 4.0, "cache_hit": 0.04},
    "deepseek-v4-pro": {"input": 9.0, "output": 27.0, "cache_hit": 0.3},
}


print("价目表（元/百万 token，示例价）：")
for model, p in PRICE_TABLE.items():
    print(f"  {model:<18} 输入 {p['input']:>5} ｜ 输出 {p['output']:>5} ｜ 缓存命中 {p['cache_hit']:>4}")

def cost_calc(usage, model, cache_hit_tokens=0):
    """从 usage 算出人民币：输入拆成命中/未命中两段分价，输出全价"""
    price = PRICE_TABLE[model]
    hit = cache_hit_tokens
    miss = usage.prompt_tokens - hit       # 未命中的输入按原价，命中的按一折价
    cost = (miss * price["input"] + hit * price["cache_hit"]
            + usage.completion_tokens * price["output"]) / 1_000_000
    return cost

CASES = [                                  # 第 08 课的 10 条转换任务，原样搬来当"流量样本"
    (7, "七"), (12, "十二"), (40, "四十"), (105, "一百零五"), (236, "二百三十六"),
    (300, "三百"), (418, "四百一十八"), (560, "五百六十"), (709, "七百零九"), (999, "九百九十九"),
]

def replay_and_bill():
    """重放 10 条任务，逐条过秤算账、汇总成账单"""
    total_cost = 0.0
    total_tokens = 0
    print(f"{'#':>2} {'输入':>4} {'输出':>4} {'单条费用(元)':>12}")
    for i, (num, cn) in enumerate(CASES, 1):
        resp = client.chat.completions.create(
            model="deepseek-flash",
            messages=[{"role": "user", "content": f"把下面的中文数字转换成阿拉伯数字，只输出数字本身：{cn}"}],
            temperature=0,                 # 抽取任务低温（第 05 课场景表）
            max_tokens=200,
        )
        cost = cost_calc(resp.usage, "deepseek-flash")
        total_cost += cost
        total_tokens += resp.usage.total_tokens
        print(f"{i:>2} {resp.usage.prompt_tokens:>4} {resp.usage.completion_tokens:>4} {cost:>13.6f}")
    print(f"—— 合计 {total_tokens} token ｜ {total_cost:.6f} 元 ｜ 同用法跑一万次 ≈ {total_cost * 10000:.1f} 元")


# print("实验1: 重放 10条任务, 逐条算账")
# replay_and_bill()

print("\n实验 2：同一段长前缀连发两次，看缓存命中怎么打折")
long_prefix = "你是中文数字转换助手。" + "转换规则：见字拆位、逐段换算、合并校验。" * 30  # 相同前缀要够长（≥64 token）
msgs = [{"role": "user", "content": f"{long_prefix}只输出数字：七"}]
first = client.chat.completions.create(model="deepseek-flash", messages=msgs, temperature=0, max_tokens=5)
second = client.chat.completions.create(model="deepseek-flash", messages=msgs, temperature=0, max_tokens=5)

def cache_hit_of(resp):
    """读 DeepSeek 扩展字段：缓存命中的输入 token 数（第 04 课埋的彩蛋）"""
    return getattr(resp.usage, "prompt_cache_hit_tokens", 0) or 0

hit1, hit2 = cache_hit_of(first), cache_hit_of(second)
print(f"  第 1 次：prompt {first.usage.prompt_tokens} token，其中缓存命中 {hit1}")
print(f"  第 2 次：prompt {second.usage.prompt_tokens} token，其中缓存命中 {hit2}")
no_cache = cost_calc(second.usage, "deepseek-flash")
with_cache = cost_calc(second.usage, "deepseek-flash", cache_hit_tokens=hit2)
print(f"  同样的输入：不命中 {no_cache:.8f} 元 ｜ 命中后 {with_cache:.8f} 元 ｜ 输入侧省 {(1 - with_cache / no_cache) * 100:.0f}%")