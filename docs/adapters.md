# 集成与验证

## 模型

把实现 complete(system, data) 的对象作为 model 参数传给 Chat。第一次调用返回含 intent 和 mood 的 JSON 字符串，第二次返回用户可见文本。允许的取值见 chat.py 的 parse_plan 和 _reply。测试替身见 tests/test_chat.py。所有模型调用都先在本机 SQLite 记一次次数，不自动重试。

## 平台桥

平台插件在验证身份后，为每个私聊使用独立 Inbox 实例和稳定的匿名 profile。用平台给出的事件 ID，禁止将消息原文当标识。下面使用虚构会话，示例路径应位于自己的数据目录。

~~~python
from shuran_core.chat import Chat
from shuran_core.inbox import Inbox
from shuran_core.model import configured

model = configured()
box = Inbox(lambda: Chat("fictional-user", "private.sqlite3", model=model))

async def on_private_message(event_id, text):
    answer = await box.receive(event_id, text)
    if answer:
        print(answer)  # 在这里接入你自己的私聊投递器
~~~

Inbox 默认合并 450 毫秒内的连续文本。新消息到达会使上一轮的结果过期，已发出的云请求仍可能计费。它保留最近 4096 个消息 ID，并以批次 ID 持久去重。跨重启分批变化时仍需平台做单条消息去重。命令需要单独鉴权处理。浏览器试聊室采用串行请求，不使用这个异步桥。

## 真实边界

- 每个对话仅使用一个写入者。profile 只做命名空间隔离。应用层负责身份、并发和权限。
- 事实和观点按 key 覆盖。召回使用中文二元片段、英文词、键名与时间权重，选前四个相关键。没有向量库和自动提取。用同一问题在写入前后对照，检查 hits 是否命中。
- tick 由宿主调用。网页服务每分钟检查一次，活动之间至少间隔两小时。每次只推进一步，不伪造停机期间的活动。
- 站内分享依赖近期来信和新画作，按服务时区 09:00 到 22:00 前考虑。容器通常使用 UTC。未回复时不追发，24 小时最多一次。
- 最近六轮保留原文。重复事件的缓存回复仅保留最近六次请求。更早的重复 ID 返回空字符串。失败的请求不复用 ID。用于去重的 ID、调用次数、用户显式写入的事实及观点会持久保存。
