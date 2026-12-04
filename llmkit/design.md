# llmkit 设计文档 · v0.1

## 1｜目标

一句话：把第 1-5 章的全部零件，总装成共用的调用底座 LLMClient。

## 2｜能力清单（需求）

| 能力 | 零件出处 | 实现课 |
|---|---|---|
| 核心调用 chat：重试/超时/预算/记账/日志一条龙 | 第 11-13、15、16、18 课 | 第 23 课 |
| 多模型注册与别名：DeepSeek + 百炼双接入 | 第 08 课选型 | 第 24 课 |
| 费用统计 get_usage_report：三维聚合报表 | 第 16 课记账 | 第 25 课 |
| 文档与测试：README / pytest / 冒烟脚本 | 第 13 课 mock 正道 | 第 26 课 |
| 流式输出 | ——（新能力） | 阶段03 |
| 工具调用循环 | ——（新能力） | 阶段05 |
| 多模态消息 | 第 03 课 content 数组埋点 | 阶段16 |

## 3｜类图

┌───────────────────┐        ┌───────────────────┐
│     LLMConfig     │        │     ChatResult    │
├───────────────────┤        ├───────────────────┤
│ model             │        │ content           │
│ base_url          │        │ model             │
│ api_key（打印隐藏） │       │ prompt_tokens     │
│ timeout_connect   │        │ completion_tokens │
│ timeout_read      │        │ total_tokens      │
│ preset            │        │ cost / secs       │
├───────────────────┤        │ finish_reason     │
│ + from_env()      │        └─────────▲─────────┘
└────────┬──────────┘                  │ chat() 返回
         │ 持有 1 份                   │
┌────────▼─────────────────────────────┴─┐
│                LLMClient                │
├─────────────────────────────────────────┤
│ registry：别名 → 模型档案（第 24 课用） │
│ records ：费用流水账本（第 25 课用）    │
├─────────────────────────────────────────┤
│ + chat()              → ChatResult      │
│ + chat_stream_stub()  → 阶段03 占位     │
│ + register_model()    → 第 24 课填肉    │
│ + get_usage_report()  → str 报表        │
│ + close()             → 第 27 课补      │
└─────────────────────────────────────────┘

## 4｜方法签名（5 个待实现）

| 方法 | 签名要点 | 填肉课 |
|---|---|---|
| chat | (messages, *, model_alias=None, scene="default", preset=None, **overrides) → ChatResult | 第 23 课 |
| chat_stream_stub | (messages, **kwargs)：只占位，防接口漂移 | 阶段03 |
| register_model | (alias, model, base_url=None, api_key=None, prices=None) | 第 24 课 |
| get_usage_report | (scene=None, model=None) → str | 第 25 课 |
| close | ()：释放底层连接 | 第 27 课 |

## 5｜配置样例

    # llm-course/.env（项目根，全项目共用）
    DEEPSEEK_API_KEY=sk-****

LLMConfig 出厂默认：deepseek-flash ／ https://api.deepseek.com ／ 5s+60s 双层超时 ／ fast 预设
