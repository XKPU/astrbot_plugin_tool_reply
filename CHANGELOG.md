# Changelog

## [v1.2.3] - 2026-12-24

### 新增
- 在 AstrBot 提交会话历史前移除被直接输出拦截丢弃的模型文本，并把本轮工具已发送的文本写入一条 assistant 消息。
- 工具发送文本写入上下文时，`@{"At": "UID"}` 记录为 `@UID`。

[v1.2.3]: https://github.com/XKPU/astrbot_plugin_tool_reply/compare/v1.2.2...v1.2.3
