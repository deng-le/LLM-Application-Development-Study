"""
常见错误码测试
"""
import os                                  # 读环境变量
from dotenv import load_dotenv             # 加载 .env 的老朋友
from openai import OpenAI                  # 通用兼容协议客户端
from openai import (                       # SDK 内置的异常类：按状态码分成子类
    AuthenticationError,                   # 401 认证失败
    BadRequestError,                       # 400 请求非法
    NotFoundError,                         # 404 资源不存在
)

load_dotenv()                              # 从 lesson10/.env 加载 Key
api_key = os.getenv("DEEPSEEK_API_KEY")    # 取出 Key
print("Key 前 6 位：", api_key[:6] + "***") # 老规矩：只露前 6 位

client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")  # 同一家门口，同一把套路

def show_error(exc, label):
    """把一个 API 异常的完整结构摊开打印——错误也是数据，先看清再处理"""
    print("=" * 46)
    print(f"【{label}】异常类型：{type(exc).__name__}")
    print(f"  状态码     ：{exc.status_code}")   # HTTP 状态码——错误分层的钥匙
    print(f"  message    ：{exc.message}")       # 服务端给的人话原因
    print(f"  body       ：{exc.body}")          # 服务端原始响应体（dict 或 None）
    print(f"  request_id ：{exc.request_id}")    # 平台追踪号——提工单/查日志

# print("实验 1：故意配一把错钥匙，看 401")
# bad_client = OpenAI(api_key="sk-THIS-IS-A-WRONG-KEY-000", base_url="https://api.deepseek.com")
# try:
#     bad_client.chat.completions.create(
#         model="deepseek-flash",
#         messages=[{"role": "user", "content": "hi"}],
#     )
# except AuthenticationError as e:            # 只接认识的异常——401 有专用类
#     show_error(e, "实验1·错Key→401")

# print("\n实验 2：报一个不存在的模型名，看 404")
# try:
#     client.chat.completions.create(
#         model="deepseek-no-such-model",     # 模型名是资源：资源不存在就是 404
#         messages=[{"role": "user", "content": "hi"}],
#     )
# except BadRequestError as e:
#     show_error(e, "实验2·错模型名→404")

print("\n实验 3：传一个超范围的 temperature，看 400")
try:
    client.chat.completions.create(
        model="deepseek-flash",
        messages=[{"role": "user", "content": "hi"}],
        temperature=99,                     # 合法区间 0~2
    )
except BadRequestError as e:
    show_error(e, "实验3·非法参数→400")

