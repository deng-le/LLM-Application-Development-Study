"""
长文本真实表现: 在 200 页书里夹一张写着"密码7391"的纸条，分别放在开头、中间、结尾  -》 文本越长，中间越容易漏
"""
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
api_key = os.getenv("DEEPSEEK_API_KEY")
print("Key 前 6 位：", api_key[:6] + "***")

client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")

MODEL = "deepseek-flash"

def estimate_tokens(text):
    """本地粗估 token：中文 1 字≈1 / 西文 4 字符≈1"""
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    return cjk + (len(text) - cjk) // 4

NEEDLE = "注意：备用服务器的管理密码是 7391，请妥善保管，不要外泄。"
QUESTION = "备用服务器的管理密码是多少？只回答数字。"


def make_haystack(n_sections):
    days = []
    for i in range(n_sections):
        cpu = 35 + (i * 7) % 20
        mem = 55 + (i * 3) % 15
        ms = 100 + (i * 11) % 50
        days.append(
            f"第{i + 1}天运维日报：系统整体运行平稳，各核心服务状态正常。"
            f"CPU 使用率 {cpu}%，内存占用 {mem}%，磁盘余量充足，"
            f"核心接口平均响应 {ms} 毫秒。数据库主从同步延迟在正常范围内，"
            f"缓存命中率保持稳定，全天无告警事件，无异常流量波动，"
            f"值班同学按时完成例行巡检并记录在案。"
        )
    return days

HAY_SHORT = make_haystack(200)
# print("第一段预览：")
# print(" ", HAY_SHORT[0][:60], "……")
# print(f"短文共 {len(HAY_SHORT)} 段，约 {estimate_tokens(''.join(HAY_SHORT))} token\n")



SPENT = []
RESULTS = {}

def plant(days, ratio):
    idx = int(len(days) * ratio)
    parts = days[:idx] + [NEEDLE] + days[idx:]
    return "\n".join(parts), idx


def run_experiment(label, days, ratio):
    doc, idx = plant(days, ratio)
    print(f"[{label} · {ratio:.0%} 位置 · 针在第 {idx} 段后 · 约 {estimate_tokens(doc)} token]")
    hits = 0
    for k in range(3):
        try:
            resp = client.chat.completions.create(
                model=MODEL,
                messages=[{"role": "user", "content": doc + "\n\n" + QUESTION}],
                temperature=0,
                # 关键修复：给足输出预算，思考模型至少 1024
                # 捞针任务本身简单，1024 足够思考 + 输出
                max_tokens=1024,
            )
        except Exception as e:
            print(f"  第{k + 1}次：调用失败 ✗  {type(e).__name__}: {e}")
            continue

        finish = resp.choices[0].finish_reason
        usage = resp.usage
        ans = (resp.choices[0].message.content or "").strip()

        # 诊断：把 reasoning_tokens 也打出来，看清思考花了多少
        reasoning_tokens = getattr(usage, "reasoning_tokens", None)
        if reasoning_tokens is None:
            # 部分 SDK 版本放在 completion_tokens_details 里
            details = getattr(usage, "completion_tokens_details", None)
            reasoning_tokens = getattr(details, "reasoning_tokens", "?") if details else "?"

        SPENT.append(usage.prompt_tokens)
        hit = "7391" in ans
        hits += 1 if hit else 0

        mark = "命中 ✓" if hit else "没捞到 ✗"
        print(f"  第{k + 1}次：答 {ans!r} → {mark}"
              f"   [finish={finish}, prompt={usage.prompt_tokens}, "
              f"completion={usage.completion_tokens}, reasoning={reasoning_tokens}]")

    return hits

print("实验一：约 2 万 token")
for ratio in (0.1, 0.5, 0.9):
    RESULTS[("短文", ratio)] = run_experiment("短文", HAY_SHORT, ratio)
    print()

print("实验二：约 8 万 token 的压力区文档")
HAY_LONG = make_haystack(800)
for ratio in (0.1, 0.5, 0.9):
    RESULTS[("长文", ratio)] = run_experiment("长文", HAY_LONG, ratio)
    print()