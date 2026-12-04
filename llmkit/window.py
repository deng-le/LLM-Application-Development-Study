"""estimate_tokens 与 budget_check：预算审计"""


def estimate_tokens(text):
    """本地粗估 token：中文 1 字≈1 / 西文 4 字符≈1（第 18 课原样搬来）"""
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    return cjk + (len(text) - cjk) // 4


def budget_check(messages, max_output=1024, window=131072, verbose=True):
    """调用前的预算审计"""
    system = messages[0]["content"] if messages[0]["role"] == "system" else ""
    current = messages[-1]["content"]
    history = "".join(m["content"] for m in messages[1:-1])
    parts = {"system": estimate_tokens(system),
             "history": estimate_tokens(history),
             "current": estimate_tokens(current),
             "output": max_output}
    used = sum(parts.values())
    ratio = used / window
    if verbose:                             # 实验脚本爱说话，工具箱要安静——要看账单才开口
        print(f"—— 预算审计（窗口 {window}）——")
        for name, tok in parts.items():
            print(f"  {name:<8}{tok:>7} token ｜ {tok / window:6.1%}")
        verdict = ("✗ 超窗——先压缩再调用，硬发必被拒" if ratio > 1 else
                   "⚠ 接近上限——考虑裁剪历史" if ratio > 0.8 else "✓ 余量充足")
        print(f"  合计    {used:>7} / {window} ｜ {ratio:6.1%} ｜ {verdict}\n")
    return ratio <= 1, parts, used