"""
超时设计：客户端、服务端与总预算
connect 连接超时、
read读超时、
总时间
"""
import os                                  # 读环境变量
import time                                # 计时用：perf_counter 高精度秒表
import httpx                               # openai 的底层 HTTP 库：Timeout 对象由它定义
from dotenv import load_dotenv             # 加载 .env 的老朋友
from openai import OpenAI                  # 通用兼容协议客户端
from openai import APITimeoutError         # 超时异常（上节课 APIConnectionError 的子类）

load_dotenv()                              # 从 lesson12/.env 加载 Key
api_key = os.getenv("DEEPSEEK_API_KEY")    # 取出 Key
print("Key 前 6 位：", api_key[:6] + "***") # 老规矩：只露前 6 位

client = OpenAI(                           # 双层超时在客户端创建时就配好
    api_key=api_key,
    base_url="https://api.deepseek.com",
    timeout=httpx.Timeout(connect=5.0, read=20.0, write=10.0, pool=5.0),  # 拨号 5 秒 / 等 20 秒
)

# print("实验1: 正常请求, 双层超时保险")
# t0 = time.perf_counter()
# resp = client.chat.completions.create(
#     model="deepseek-flash",
#     messages=[{ "role": "user", "content": "用一句话解释什么是网络超时" }]
# )
# print(f" 正常返回, 用时 {time.perf_counter() - t0:.1f} 秒")

print("\n实验 2：慢请求 + 3 秒读超时")
strict = client.with_options(timeout=httpx.Timeout(connect=5.0, read=3.0, write=10.0, pool=5.0))  # 复制客户端，只调严超时
try:
    strict.chat.completions.create(        # 大输出 + 长问题：响应必然慢于 3 秒
        model="deepseek-flash",
        messages=[{"role": "user", "content": "详细论述 TCP 从建立到关闭的全过程，从三次握手讲起，写满为止"}],
        max_tokens=4000,
    )
    print("  居然 3 秒内就完成了（网络超快，换长题目再试）")
except APITimeoutError:                    # 读超时专用异常：3 秒没等到响应
    print("  读超时触发：3 秒内没等到响应——注意，请求可能已发出、已计费！")
