# Changelog

## [v1.2.0] - 2026-12-14

### 新增

- 允许模型返回空响应而不重试：新增配置项 `allow_empty_output`（默认开启），`on_llm_request` 据此设置 `req.allow_empty_model_output`，运行器不再把空输出当作错误重试或切换到备用提供商，「本轮不回复」可安静结束。
- 开启 `allow_empty_output` 时清洗「不得返回空回复」类提示词（如 You MUST NOT return an empty response），避免其与空回复冲突；该清洗独立于「清洗直出提示词」开关。
- 清洗范围收窄到 AstrBot 核心自身注入的提示词块与核心工具描述，不再触碰用户人设与其他插件、MCP 的文本。
- `reply_to_user` 新增 `at_uids` 参数：按 UID @ 人，正文用 `@{N}` / `{N}` 占位符可在任意消息的句中任意位置插入；与自动 @ 并存，未用占位符的 UID 在首条消息开头 @ 一次。
- `reply_to_user` 新增可选 `quote_message_id` 参数：由「允许模型引用消息」（`allow_model_quote`）控制，开启时才解析使用、关闭时忽略；每条消息可引用各自的消息（`messages` 项可写成 `{text, quote_message_id}` 单独指定，顶层作默认）。未提供显式 ID 时回落到 `reply_with_quote`（开启则引用发送人消息）；引用不跨调用继承。
- 新增开关「允许模型引用消息」（`allow_model_quote`，默认关）与整数配置「映射表包含的最近非 BOT 消息条数」（`quote_recent_non_bot_count`，默认 10）。开启后从消息历史取最近 N 条非 BOT 消息及这些消息区间内的全部 BOT 消息（不限制条数），生成 id/时间/发送者 UID/内容的 `<message_ids>` 表，以临时（不入库）内容块随用户消息注入，供模型填 `quote_message_id`；关闭时不注入。

[v1.2.0]: https://github.com/XKPU/astrbot_plugin_tool_reply/compare/v1.1.0...v1.2.0

## [v1.1.0] - 2026-11-28

### 新增

- 直出提示词清洗：`on_llm_request` 按句子过滤 System Prompt 与工具 description 中「直接输出」「必须输出文本」类提示词，再追加本插件提示词，避免 AstrBot 等来源的直出要求与工具化回复冲突；清洗不会误伤本插件自己注入的片段，改写工具描述时复制副本，不污染全局工具管理器。
- 新增配置项 `clean_direct_output_prompt`（默认开启）控制是否清洗，内置规则按语义特征匹配，不绑定具体文案。
- 开启 `log_tool_call` 时，在日志中记录被清洗掉的句子，便于排查冲突与误伤。

[v1.1.0]: https://github.com/XKPU/astrbot_plugin_tool_reply/compare/v1.0.0...v1.1.0
