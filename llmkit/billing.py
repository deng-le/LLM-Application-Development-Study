"""
PRICE_TABLE 与 cost_calc
费用计算
"""

PRICE_TABLE = {                            # 价目表：元/百万 token——数字为教学示例，以平台当日价目为准
    "deepseek-flash": {"input": 2.0, "output": 8.0, "cache_hit": 0.2},
    "deepseek-v4-pro": {"input": 4.0, "output": 16.0, "cache_hit": 0.4},
}

def cost_calc(usage, model, cache_hit_tokens=0):
    """从 usage 算出人民币：输入拆成命中/未命中两段分价，输出全价"""
    price = PRICE_TABLE[model]
    hit = cache_hit_tokens
    miss = usage.prompt_tokens - hit       # 未命中的输入按原价，命中的按一折价
    cost = (miss * price["input"] + hit * price["cache_hit"]
            + usage.completion_tokens * price["output"]) / 1_000_000
    return cost