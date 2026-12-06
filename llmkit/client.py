"""通用 LLMClient """

import json                     # 费用流水一行一个json
from datetime import datetime
from time import perf_counter

import httpx # Open AI sdk 的底层HTTP库工具
from openai import OpenAI

from .config import LLMConfig, ChatResult   # 数据骨架从隔壁搬来（包内用相对导入）
from .params import PRESETS
from .billing import cost_calc,PRICE_TABLE
from .err_handler import call_with_retry
from .window import budget_check
from .template import TemplateLoader


class LLMClient:
    """ 通用 LLMClient :多模型、自动重试、费用统计、日志"""

    def __init__(self, config: LLMConfig| None = None):
        self.config = config or LLMConfig.from_env()  # 没给档案就自己从 .env 造一份
        self.registry = {}  # 模型注册表
        self.records = []  # 费用流水
        self._engines = {}
        self._openai = self._engine_for(  # 默认引擎也走池——超时装甲在池里只穿一次
            self.config.base_url, self.config.api_key)
        self.templates = TemplateLoader()

    def chat(self, messages, *, model_alias=None, scene="default", preset=None, **overrides):
        """
        六道工序: 参数组装 -> 预算预警 -> 带重试调用 -> 算账 -> 记两笔账 -> 开回执
        """
        # 1. 参数组装
        p = dict(PRESETS[preset or self.config.preset])
        p.update(overrides)
        model = p.pop("model")
        max_tokens = p.pop("max_tokens", None)
        p.pop("reason", "")
        kwargs = dict(p)
        if max_tokens is not None:
            kwargs["max_tokens"] = max_tokens

        # 1.5 模型路由 - 显示别名最优先, 否则用预设模型
        engine = self._openai
        if model_alias:
            prof = self.registry.get(model_alias)
            if prof is None:
                raise KeyError(f"未注册的模型别名: {model_alias}-- register_model()")
            model = prof["model"]  # 别名带来的真实模型, 就覆盖默认模型
            engine = self._engine_for(prof["base_url"], prof["api_key"])

        # 2. 上下文窗口预算预警--只提醒不拦截
        ok, _, used = budget_check(messages, verbose=False)
        if not ok:
            print(f"预算预警: 约{used} token, 超出了128k 窗口--硬发大概率会被拒绝")
        # 3. 带重试调用
        t0 = perf_counter()
        resp = call_with_retry(
            engine.chat.completions.create,
            messages=messages, model=model,
            summary=f"[{scene}] {messages[-1]['content'][:20]}",
            **kwargs
        )
        secs = perf_counter() - t0
        # 4. 算账 -> 记两笔账 -> 开回执
        return self._settle(resp, scene, secs, model)

    def _settle(self, resp, scene, secs, model):
        """
        内部落账: 算账 -> 内容流水 + JSONL落盘 -> 组装回执
        """
        hit = getattr(resp.usage, "prompt_cache_hit_tokens", 0)
        cost = cost_calc(resp.usage, model, cache_hit_tokens=hit)
        rec = {
            "time": datetime.now().isoformat(timespec="seconds"),
            "model": resp.model,
            "scene": scene,
            "prompt_tokens": resp.usage.prompt_tokens,
            "completion_tokens": resp.usage.completion_tokens,
            "total_tokens": resp.usage.total_tokens,
            "cost": round(cost, 6), "secs": round(secs, 3),
        }
        self.records.append(rec)  # 账本一：内存流水
        with open("usage_log.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")  # 账本二：落盘流水
        return ChatResult(
            content=resp.choices[0].message.content,
            model=resp.model,  # 回执记实际服务模型
            prompt_tokens=resp.usage.prompt_tokens,
            completion_tokens=resp.usage.completion_tokens,
            total_tokens=resp.usage.total_tokens,
            cost=rec["cost"], secs=rec["secs"],
            finish_reason=resp.choices[0].finish_reason,
        )

    def chat_stream_stub(self, messages, **kwargs):
        """流式占位"""
        raise NotImplementedError("chat_stream_stub() ")

    def chat_with_template(self, name, variables, *, scene="template", preset=None, **overrides):
        """模板调用"""
        prompt = self.templates.render(name, **variables)
        return self.chat([{"role": "user", "content": prompt}],
                         scene=scene, preset=preset, **overrides)

    def _engine_for(self, base_url, api_key):
        """引擎池：同一 (端点, 钥匙) 只建一个 OpenAI 底层客户端，复用连接"""
        key = (base_url, api_key)
        if key not in self._engines:
            self._engines[key] = OpenAI(
                api_key=api_key, base_url=base_url,
                timeout=httpx.Timeout(  # 每个引擎都穿同一套超时装甲
                    self.config.timeout_connect, read=self.config.timeout_read,
                    write=10.0, pool=5.0),
            )
        return self._engines[key]

    def register_model(self, alias, model, base_url=None, api_key=None, prices=None):
        """ 不同模型注册：把"业务别名 → 真实模型 + 端点 + 钥匙"档案登记进 registry
            prices 扩展价目表
        """
        if prices:
            PRICE_TABLE[model] = prices  # 价目表是全局配置：注册即扩充，算账不用改
        self.registry[alias] = {
            "model": model,
            "base_url": base_url or self.config.base_url,  # 不给就用默认端点（DeepSeek）
            "api_key": api_key or self.config.api_key,  # 不给就用默认钥匙
        }
        return self.registry[alias]  # 返回档案，方便打印验收

    def get_usage_report(self, scene=None, model=None):
        """费用报表：内存账本按场景/模型二维聚合 + 时间范围，返回表格文本
                scene/model 传了就先过滤再聚合——三维查询的钥匙在调用方手里
        """
        recs = self.records
        # 过滤指定
        if scene:
            recs = [r for r in recs if r["scene"] == scene]
        if model:
            recs = [r for r in recs if r["model"] == model]
        if not recs:
            return "（无流水——先跑几次 chat() 再来看账）"

        def agg(key):
            """按 key 分桶累计：次数/token/费用/耗时"""
            table = {}
            for r in recs:
                t = table.setdefault(key(r), {"calls": 0, "tokens": 0, "cost": 0.0, "secs": 0.0})
                t["calls"] += 1
                t["tokens"] += r["total_tokens"]
                t["cost"] += r["cost"]
                t["secs"] += r["secs"]
            return table

        lines = [f"llmkit 费用报表 ｜ {recs[0]['time']} ~ {recs[-1]['time']} ｜ {len(recs)} 次调用"]

        for dim, key in (("按场景", lambda r: r["scene"]), ("按模型", lambda r: r["model"])):
            lines.append(f"\n—— {dim} ——")
            lines.append(f"  {'名称':<12}{'次数':>4}{'token':>9}{'费用(元)':>10}{'耗时(s)':>9}")
            for name, t in sorted(agg(key).items(), key=lambda kv: -kv[1]["cost"]):
                lines.append(f"  {name:<12}{t['calls']:>4}{t['tokens']:>9}{t['cost']:>10.4f}{t['secs']:>9.1f}")

        lines.append(f"\n合计：{len(recs)} 次 ｜ {sum(r['total_tokens'] for r in recs)} token ｜ "
                     f"{sum(r['cost'] for r in recs):.4f} 元 ｜ 累计耗时 {sum(r['secs'] for r in recs):.1f}s")
        return "\n".join(lines)


    def close(self):
        """释放底层连接：谁开门谁锁门——第 27 课压测前补上，短脚本可以不管"""
        for engine in self._engines.values():
            engine.close()
        self._engines.clear()


if __name__ == "__main__":
    client = LLMClient()
    print("llmkit 自检: 实例化 OK, 默认模型", client.config.model)