"""PRESETS 参数预设"""

PRESETS = {                                # 四套参数预设："场景 → 参数"决策表的代码化
    "extraction": {
        "model": "deepseek-flash",
        "temperature": 0,
        "max_tokens": 300,
        "reason": "抽取/解析：答案唯一要复现，低温锁稳 + 紧上限",
    },
    "fast": {
        "model": "deepseek-flash",
        "temperature": 0.3,
        "max_tokens": 200,
        "reason": "分类/客服：要快要省，轻量款 + 低中温 + 小上限",
    },
    "creative": {
        "model": "deepseek-flash",
        "temperature": 1.1,
        "max_tokens": 800,
        "reason": "文案/头脑风暴：要发散，高温 + 大上限容纳长文",
    },
    "reasoning": {
        "model": "deepseek-v4-pro",
        "temperature": 0,
        "max_tokens": None,
        "reason": "数学/逻辑/代码难题：推理款，不掐思考",
    },
}