"""
max_tokens与stop
"""
import os                                  # 读环境变量
from dotenv import load_dotenv             # 加载 .env 的老朋友
from openai import OpenAI                  # 通用兼容协议客户端

load_dotenv()                              # 从 lesson06/.env 加载 Key
api_key = os.getenv("DEEPSEEK_API_KEY")    # 取出 Key
print("Key 前 6 位：", api_key[:6] + "***") # 老规矩：只露前 6 位

client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")  # 同一家门口，同一把套路

def write_with_limit(topic, max_tokens):
    """带着输出上限写短文，打印结束原因、实际用量和正文"""
    resp = client.chat.completions.create( # 今天的第一个刹车：max_tokens
        model="deepseek-flash",
        messages=[{"role": "user", "content": f"写一段介绍{topic}的短文，分三段，每段两三句话。"}],
        max_tokens=max_tokens,             # 输出写满这个 token 数立刻停，句子断没断完不管
    )
    text = resp.choices[0].message.content
    reason = resp.choices[0].finish_reason # stop=自然说完；length=被刹车掐断
    u = resp.usage
    assert u.completion_tokens <= max_tokens  # 验账：实际输出永远不超上限（保险丝生效）
    print("=" * 46)
    print(f"【max_tokens={max_tokens}】finish_reason={reason}，实际输出 {u.completion_tokens} token")
    print(f"正文（{len(text)} 字）：")
    print(text)
    print()

# write_with_limit("西湖", 50)
# write_with_limit("西湖", 200)
# write_with_limit("西湖", 800)

def first_paragraph_only(topic):
    """第二个刹车：stop 序列——正文里一出现空行就立刻停车"""
    resp = client.chat.completions.create(
        model="deepseek-flash",
        messages=[{"role": "user", "content": f"写一段介绍{topic}的短文，分三段。"}],
        stop=["\n\n"],                     # 命中任一序列即停；命中的序列不计入正文
    )
    text = resp.choices[0].message.content
    print("=" * 46)
    print(f"【stop=['\\n\\n']】finish_reason={resp.choices[0].finish_reason}，只拿到第一段（{len(text)} 字）：")
    print(text)

first_paragraph_only("西湖")