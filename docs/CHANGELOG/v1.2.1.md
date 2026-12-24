# Changelog

## [v1.2.1] - 2026-12-14

### 变更
- `reply_to_user` 的 @ 语法改为正文内联 JSON 标记 `@{"At": "UID"}`：可直接在任意消息的句中任意位置 @ 该 UID，不再提供单独的 `at_uids` 参数；形状特殊，普通文本几乎不会误触发。与自动 @ 并存，正文已 @ 发送人时不重复 @。

[v1.2.1]: https://github.com/XKPU/astrbot_plugin_tool_reply/compare/v1.2.0...v1.2.1