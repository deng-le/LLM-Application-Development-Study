"""
成本观测
"""

import os                                  # 读环境变量
import time                                # 计时：每次调用的耗时也是账目
import json                                # JSONL 流水的载体
from datetime import datetime              # 账目时间戳
from dotenv import load_dotenv             # 加载 .env 的老朋友
from openai import OpenAI                  # 通用兼容协议客户端

load_dotenv()                              # 从 lesson16/.env 加载 Key
api_key = os.getenv("DEEPSEEK_API_KEY")    # 取出 Key
print("Key 前 6 位：", api_key[:6] + "***") # 老规矩：只露前 6 位

client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")  # 同一家门口，同一把套路

PRICE_TABLE = {  # 价目表：元/百万 token——数字为教学示例，以平台当日价目为准
    "deepseek-flash": {"input": 2.0, "output": 4.0, "cache_hit": 0.04},
    "deepseek-v4-pro": {"input": 9.0, "output": 27.0, "cache_hit": 0.30},
}

def cost_calc(usage, model, cache_hit_tokens=0):
    """从 usage 算出人民币：输入拆成命中/未命中两段分价，输出全价"""
    price = PRICE_TABLE[model]
    hit = cache_hit_tokens
    miss = usage.prompt_tokens - hit  # 未命中的输入按原价，命中的按一折价
    cost = (miss * price["input"] + hit * price["cache_hit"]
            + usage.completion_tokens * price["output"]) / 1_000_000
    return cost

def log_usage(usage, model, scene, cost, secs):
    """把一次调用记进流水账 usage_log.jsonl——成本报表的原始数据"""
    hit = getattr(usage, "prompt_cache_hit_tokens", 0) or 0
    record = {
        "time": datetime.now().isoformat(timespec="seconds"),
        "model": model,                    # 维度二：钱花在哪个模型上
        "scene": scene,                    # 维度一：钱花在哪个业务上——场景标签是报表的灵魂
        "prompt_tokens": usage.prompt_tokens,
        "completion_tokens": usage.completion_tokens,
        "total_tokens": usage.total_tokens,
        "cache_hit": hit,
        "cost": round(cost, 8),            # 费用预先算好，聚合时不再算数
        "secs": round(secs, 2),            # 延迟：性价比的分母
    }
    with open("usage_log.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

def call_and_log(model, scene, question):
    """一次调用一条流水：调用 → 掐表 → 算账 → 记账，一个函数全包"""
    t0 = time.perf_counter()
    resp = client.chat.completions.create( # 不设 max_tokens：v4-pro 的思考也要额度（第 08 课结论）
        model=model,
        messages=[{"role": "user", "content": question}],
        temperature=0,
    )
    secs = time.perf_counter() - t0
    cost = cost_calc(resp.usage, model)
    log_usage(resp.usage, model, scene, cost, secs)
    print(f"  [{scene:<9}] {model:<18} {resp.usage.total_tokens:>4} token ｜ {cost:.6f} 元 ｜ {secs:.1f}s")
    return resp.choices[0].message.content

print("混合流量 6 条：3 个场景 × 不同模型")
TASKS = [                                  # 场景标签用英文短词：聚合表的索引更整齐
    ("summarize", "deepseek-flash", "用一句话总结这条用户反馈：App 一打开订单页就闪退，重装两次都这样，很生气"),
    ("summarize", "deepseek-flash", "用一句话总结这条用户反馈：登录验证码要十分钟才到，不过客服态度还不错"),
    ("sentiment", "deepseek-flash", "判断这条评价是正面还是负面，只回答两个字：物流很快，包装完好，五星好评"),
    ("sentiment", "deepseek-flash", "判断这条评价是正面还是负面，只回答两个字：广告说没有广告，结果满屏都是广告"),
    ("reasoning", "deepseek-flash", "球队得了 90 分，两分球比三分球多 10 个，三分球进了几个？只输出数字"),
    ("reasoning", "deepseek-v4-pro", "球队得了 90 分，两分球比三分球多 10 个，三分球进了几个？只输出数字"),
]
# for scene, model, question in TASKS:
#     call_and_log(model, scene, question)

import pandas as pd

def summarize(path="usage_log.jsonl"):
    """
    读流水账, 按场景/按模型聚合出两张成本汇总表 -- 十行回答"前花在哪里"
    """
    df = pd.read_json(path, lines=True)
    for dim in ("scene", "model"):
        tabel = df.groupby(dim).agg(
            calls=("cost", "size"),
            tokens=("total_tokens", "sum"),
            cost=("cost", "sum"),
            avg_secs=("secs", "mean")
        )
        print(f"按照{dim}聚合")
        print(tabel.round(6))
        print()

print("第一份成本报表")
summarize()