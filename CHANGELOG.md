# Changelog

## [v1.1.0] - 2026-11-28

### 新增

- 直出提示词清洗：`on_llm_request` 按句子过滤 System Prompt 中「直接输出」「必须输出文本」类提示词，再追加本插件提示词，避免 AstrBot 等来源的直出要求与工具化回复冲突；清洗不会误伤本插件自己注入的片段。
- 新增配置项 `clean_direct_output_prompt`（默认开启）控制是否清洗，以及 `prompt_clean_patterns` 提供自定义正则规则（每行一条、不区分大小写，留空使用内置规则）；提示词语义变化时无需改代码即可补充规则。
- 开启 `log_tool_call` 时，在日志中记录被清洗掉的句子，便于排查冲突与误伤。

[v1.1.0]: https://github.com/XKPU/astrbot_plugin_tool_reply/compare/v1.0.0...v1.1.0
