# Shuran Core

一个可以在本机试聊的 AI 角色框架。它把用户记忆、角色观点、情绪余波和创作进度分开保存，让你能观察这些状态怎样影响下一次对话。

*An open-source, local-first companion framework with an optional Chat Completions provider, a browser playground and a persistent sketchbook.*

## 我为什么做舒然

有一段时间，我给舒然加了很多功能，聊天却越来越没意思了。

我只发了两个字，她能回好几段。我想随口吐槽，她已经开始帮我安排下一步。后台显示她有记忆、有情绪、有自己的生活，可真聊起来，我经常感觉不到这些东西。

我最想弄明白的是，**如果把一个模块关掉，我能从她下一句话里听出区别吗？**

比如，我说今天只想吐槽，她能不能先听我说完？假设我喜欢海蓝，她喜欢暖橙，过几天再问，她还分得清谁喜欢什么吗？我没找她的那段时间，早上那幅只铺了底色的画，到了晚上会多出几道水纹吗？

这些小事，才是我想做的“数字生命”。我希望她记得我们聊过什么，也保留一点和我不同的地方。

我把这套方法开源，是想让别人也能亲手试一试。你可以给角色完全不同的性格，换一个模型，改一条记忆，看看哪一次改变真的让你更愿意跟它聊天。

## 先试一个分歧

![在试聊室分别写入海蓝与暖橙，观察回答和命中的记忆](docs/overview.png)

克隆后运行，Python 3.10+，离线演示只用标准库。

~~~sh
git clone https://github.com/hanbbb258/Shuran-Core.git
cd Shuran-Core
python -m shuran_core.server
~~~

打开 [本机试聊室](http://127.0.0.1:8765)。依次点击输入框上方的三个示例，刷新后再问一次。推荐先用上面的 Python 命令启动。仓库也提供 Docker Compose 配置，已通过配置解析，容器启动尚未完成端到端验证。

~~~sh
docker compose up -d --build
~~~

| 在试聊室输入 | 观察什么 |
| --- | --- |
| /remember 配色=海蓝 | 记录用户偏好 |
| /opinion 配色=暖橙 | 单独设置角色的观点 |
| 你和我分别喜欢什么配色？ | 看回答和右侧检索关键词 |
| /forget 配色 | 删除用户事实、清空近期对话和回复缓存 |
| 再说说配色 | 角色仍保留暖橙这个选择 |
| /study 绘画 | 增加兴趣权重，小画每隔至少两小时推进一步 |

![绘画进度](docs/study.svg)

## 接入模型

默认是**离线规则演示**。要自由聊天，请在本机设置以下环境变量并重启。Compose 可以从本机未提交的 .env 读取，直接运行 Python 时请在启动进程的环境中设置。不要把密钥写进代码、截图或 Issue。

| 变量 | 作用 |
| --- | --- |
| SHURAN_MODEL | 服务商提供的模型 ID，与密钥一起设置 |
| SHURAN_API_KEY | 本机保存的服务商密钥 |
| SHURAN_BASE_URL | 可信的 HTTPS 接口根路径，默认 https://api.openai.com/v1 ，程序追加 /chat/completions |
| SHURAN_PERSONA | 可选角色说明，默认角色小岚喜欢画画 |
| SHURAN_LIMIT | 每个数据库按 UTC 自然日限制模型调用次数，默认 40 次，正常一轮 2 次，失败尝试也计数 |
| SHURAN_OFFERS | 默认 0，设为 1 允许在试聊室内分享新画作，保持服务运行才生效 |

模型模式会把本轮输入、最近六轮、相关记忆和角色状态发送到你选择的服务。第一步只取意图与情绪，第二步结合这些字段生成回复。服务需要支持 Chat Completions 文本响应及按提示输出 JSON。调用次数上限不等于实际费用上限。

## 如何验证它做了什么

~~~python
from shuran_core.chat import Chat

app = Chat()  # 内存数据库，默认不联网
try:
    app.ask("/remember 配色=海蓝", "a")
    app.ask("/opinion 配色=暖橙", "b")
    print(app.ask("还记得配色吗？", "c"))
    print(app.state()["hits"])
finally:
    app.close()
~~~

- [状态库 API](docs/library.md) 涵盖情绪衰减、兴趣累计与数字绘画。
- [对话和适配器](docs/adapters.md) 介绍自定义模型、消息合并、过期回复拦截及存储边界。
- 运行 `python -m unittest discover -s tests -v` 可离线复现实验。

## 当前边界

这是单用户本地试聊室，没有登录认证。不要暴露到公网、共享局域网或不可信容器网络。浏览器数据保存在服务所在机器。Python 默认使用用户目录下的 .shuran-core/demo.sqlite3，Compose 使用 journal 卷。文件是明文，删除当前记忆不会擦除旧备份或 SQLite 空闲页。

本版以显式命令写入长期事实和观点，使用关键词与时间排序检索。角色的活动由规则调度。站内分享只写入本地对话，不连接外部聊天账号。示例使用虚构数据。框架不会自行训练模型，也不包含任何人的私人档案。

[MIT License](LICENSE)
