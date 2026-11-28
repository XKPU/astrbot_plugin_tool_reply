# Changelog

## [v1.1.0] - 2026-11-28

### 新增

- 直出提示词清洗：`on_llm_request` 按句子过滤 System Prompt 与工具 description 中「直接输出」「必须输出文本」类提示词，再追加本插件提示词，避免 AstrBot 等来源的直出要求与工具化回复冲突；清洗不会误伤本插件自己注入的片段，改写工具描述时复制副本，不污染全局工具管理器。
- 新增配置项 `clean_direct_output_prompt`（默认开启）控制是否清洗，内置规则按语义特征匹配，不绑定具体文案。
- 开启 `log_tool_call` 时，在日志中记录被清洗掉的句子，便于排查冲突与误伤。

[v1.1.0]: https://github.com/XKPU/astrbot_plugin_tool_reply/compare/v1.0.0...v1.1.0
