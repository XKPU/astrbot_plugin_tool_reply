# Changelog

## [v1.2.2] - 2026-12-20

### 修复
- `reply_to_user` 的 `messages` 项 JSON Schema 由 `type: ["string", "object"]`（同层带 `required: ["text"]`）改为 `anyOf`：字符串与对象分支分别声明，`required` 仅属于对象分支。Google 转换结果现为 `{"anyOf":[{"type":"string"},{"type":"object","required":["text"],"properties":{...}}]}`，不再产生「`type` 变为 `string` 却仍带 `required`」的非法声明。

[v1.2.2]: https://github.com/XKPU/astrbot_plugin_tool_reply/compare/v1.2.1...v1.2.2