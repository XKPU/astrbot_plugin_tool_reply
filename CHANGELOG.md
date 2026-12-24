# Changelog

## [v1.2.3] - 2026-12-24

### 新增
- 会话上下文与用户实际收到的一致：`@filter.on_agent_done` 在 AstrBot 提交会话历史前移除被直接输出拦截丢弃的模型文本，并把本轮工具已发送的文本写入一条 assistant 消息；后续轮次只看到真正发出去的内容，已发送的回复也不会因为工具调用而从上下文缺失。
- 上下文中的 @ 记录为 `@UID`：工具发送文本写入上下文时，`@{"At": "UID"}` 渲染为 `@UID`，保留被 @ 的对象；内置去重列表仍按纯文本记录（去除 @ 标记），与 AstrBot 自身判定保持一致。

[v1.2.3]: https://github.com/XKPU/astrbot_plugin_tool_reply/compare/v1.2.2...v1.2.3

## [v1.2.2] - 2026-12-20

### 修复
- `reply_to_user` 的 `messages` 项 JSON Schema 由 `type: ["string", "object"]`（同层带 `required: ["text"]`）改为 `anyOf`：字符串与对象分支分别声明，`required` 仅属于对象分支。Google 转换结果现为 `{"anyOf":[{"type":"string"},{"type":"object","required":["text"],"properties":{...}}]}`，不再产生「`type` 变为 `string` 却仍带 `required`」的非法声明。

[v1.2.2]: https://github.com/XKPU/astrbot_plugin_tool_reply/compare/v1.2.1...v1.2.2