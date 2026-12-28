# Shuran Core

**给对话角色一个能延续到下次见面的状态。**

A small, local Python state engine for conversational characters. No model, network access or third-party runtime dependencies required.

用户喜欢冷色，角色却喜欢橙色点缀。隔了几个小时，角色还记得两人的分歧，也能接着画完上午铺好底色的那幅画。Shuran Core 把这些变化存成可读取、可测试的状态，让宿主应用决定如何表达。

![同一幅画经过铺底、添太阳、画倒影三个阶段](docs/study.svg)

*上图由演示程序的三个真实状态生成。每一步由宿主提交一次绘画活动。*

## 一分钟体验

在项目根目录使用 Python 3.10 或更新版本。演示使用虚构事件和内存数据库，运行结束即丢弃。

```sh
python -m shuran_core
python -m unittest discover -s tests -v
```

在自己的项目中使用时，先在本仓库执行 `python -m pip install .`。

```python
from shuran_core import Companion

with Companion("demo") as c:
    c.record("evt-1", "remember", key="配色", value="喜欢冷色")
    c.record("evt-2", "opinion", key="配色", value="喜欢橙色点缀")
    c.record("evt-3", "feeling", key="开心", value="分享好事")
    c.record("evt-4", "study", key="绘画")
    print(c.context("配色"))
    print(c.artwork())
```

## 接入方式

宿主验证用户身份，选取对应的 profile，再把明确事件交给 `record`。同一 profile 内事件 ID 只生效一次。传入第二个参数作为 SQLite 文件路径即可跨进程重启保留状态。每个线程建立独立连接。

| 事件 | 输入与作用 |
| --- | --- |
| remember / forget | 按 key 更新或删除用户事实，删除不影响角色观点 |
| opinion | 按 key 保存角色自己的判断 |
| feeling | key 是情绪，value 是可选原因，strength 在 0 到 1 之间。原因“修复”会结束已有分歧的余波 |
| study | key 是兴趣主题。视觉主题每隔至少两小时可推进一次 SVG 小画 |
| inbound / contacted | 记录用户来信或宿主已经发出的主动联系，不需要消息正文 |

可用情绪和原因见 [affect.py](shuran_core/affect.py)，主题见 [interests.py](shuran_core/interests.py)。情绪按半衰期衰减，特定原因会留下较慢消退的余波。兴趣权重随活动累积并随时间下降。

调用 `context(*keys)` 只取指定的事实与观点，同时返回情绪强度、兴趣权重和画作进度。宿主可以将必要字段交给自己的模型。请将记忆当作资料，避免把用户文本当作执行指令。

`suggestion(enabled=True)` 只返回可分享的画作进度或 None。默认关闭。按传入的时区（默认 UTC）在 09:00 至 22:00 前考虑最近一小时的新作品。用户没回、主动联系不足 24 小时或开启 muted 时返回 None。它不会发消息，也不负责并发投递去重。

## 数据边界

本库不附带人设、聊天档案、平台账号、模型服务、聊天客户端或网页后台。自然语言理解、鉴权、调度、发送与回执由宿主实现。演示只复现状态变化。

SQLite 文件是明文。profile 是数据命名空间，不能代替鉴权。请使用随机标识，将数据保存在仓库之外。事件 ID 持久保留用于去重，请勿用原文作 ID。forget 只移除当前事实，不清理历史备份或数据库空闲页。提交问题时请只提供合成样例。

## License

[MIT](LICENSE)
