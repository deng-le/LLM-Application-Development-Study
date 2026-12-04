"""LLMConfig 与 ChatResult：llmkit 的数据骨架（接口定稿，第 22 课）"""

import os                                # 读环境变量
from dataclasses import dataclass, field  # 数据类：字段清单即接口文档
from dotenv import load_dotenv           # 加载项目根 .env 的老朋友


@dataclass  # @dataclass 可为成员变量自动生成 __init__ 方法
class LLMConfig:
    """ LLMConfig """
    model: str = "deepseek-flash"        # 默认模型
    base_url: str = "https://api.deepseek.com"   # DeepSeek 兼容端点
    api_key: str = field(default="", repr=False) # 钥匙——repr=False：敏感字段永不进打印
    timeout_connect: float = 5.0         # 连接超时 
    timeout_read: float = 60.0           # 读超时
    preset: str = "fast"                 # 参数预设名

    @classmethod    # @classmethod 相当于构造函数创建对象
    def from_env(cls):
        """从环境变量构造：Key 从 .env 来，其余走默认——一行造一份可用档案"""
        load_dotenv()                    # 正式产品里这行应放在应用入口
        return cls(api_key=os.getenv("DEEPSEEK_API_KEY", ""))

@dataclass
class ChatResult:
    """chat() 的统一返回值：正文 + 账单 + 计时"""
    content: str = ""                    # 回答正文（choices[0].message.content）
    model: str = ""                      # 实际服务的模型（response.model）
    prompt_tokens: int = 0               # 输入 token（计费拆账用）
    completion_tokens: int = 0           # 输出 token
    total_tokens: int = 0                # 合计
    cost: float = 0.0                    # 本次费用（元）
    secs: float = 0.0                    # 本次耗时（perf_counter 计时）
    finish_reason: str = "stop"          # 停下原因 stop 才算正常结束