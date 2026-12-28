# astrbot_plugin_tool_reply

[![GitHub release](https://img.shields.io/github/v/release/XKPU/astrbot_plugin_tool_reply?logo=github)](https://github.com/XKPU/astrbot_plugin_tool_reply)
[![License](https://img.shields.io/badge/license-AGPL--3.0-green)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-AstrBot-purple)](https://github.com/AstrBotDevs/AstrBot)
[![Author](https://custom-icon-badges.demolab.com/badge/author-K__PU-orange?logo=k_pu)](https://github.com/XKPU)

让模型不直接输出文本，而是调用 `reply_to_user` 工具把回复内容发送给用户。

## 目录

- [功能](#功能)
- [快速开始](#快速开始)
- [文档](#文档)
- [配置项](#配置项)
- [实现说明](#实现说明)
- [已知限制](#已知限制)
- [许可证](#许可证)

## 功能

| 功能 | 说明 |
| --- | --- |
| 总开关 | 「插件开关」开启时启用、关闭时完全停用（不注册工具、不注入提示词、不拦截输出） |
| `reply_to_user` 工具 | 模型通过该工具提交回复文本，每个列表项对应一条独立消息；正文里写 `@{"At": "UID"}` 即可 @ 该用户（可在任意消息的句中任意位置）；`quote_message_id` 开启「允许模型引用消息」后生效（每条消息可引用各自的消息，可用 `messages` 中每项的 `quote_message_id` 逐条指定） |
| 消息 ID 映射表 | 独立开关「允许模型引用消息」。AstrBot 不向模型暴露平台消息 ID，开启后把「最近 N 条非 BOT 消息 + 该区间内全部 BOT 消息」的 id/时间/发送者 UID/内容映射表随用户消息以临时（不入库）内容块注入，供模型填 `quote_message_id`；N 由配置项「映射表包含的最近非 BOT 消息条数」决定 |
| 提示词注入 | 在每次 LLM 请求的 System Prompt 末尾追加规则，要求模型必须通过工具回复 |
| 直出提示词清洗 | 按句子过滤 **AstrBot 核心自身注入**的「直接输出」「必须输出文本」类提示词，范围包括核心提示词块与核心工具描述；不触碰用户人设（persona）与其他插件、MCP 的文本；使用内置规则，不绑定具体文案 |
| 直接输出拦截 | 在发送前按策略清除模型直接生成的文本，默认「始终丢弃」，模型可不调用工具而不回复 |
| 空回复免重试 | 模型可返回空内容表示「本轮不回复」；插件关闭 AstrBot 对空输出的自动重试与备用提供商切换，并清洗「不得返回空回复」类提示词（如 You MUST NOT return an empty response），避免被迫反复生成内容 |
| 工具补齐 | 请求前检查 `func_tool` 是否包含 `reply_to_user`，缺失时补入，避免被插件工具过滤剔除 |
| @ / 引用 | 默认按配置 @ 发送人或引用发送人消息（跟随 AstrBot）；模型也可在正文用 `@{"At": "UID"}` 在任意消息句中 @ 人（与自动 @ 并存），或在开启「允许模型引用消息」时覆盖引用目标 |

## 快速开始

1. 将本目录放入 AstrBot 的 `data/plugins/` 下并重载插件。
2. 无需额外配置即可使用，模型会在下一轮对话开始通过 `reply_to_user` 输出。
3. 在插件配置页按需调整策略、提示词与日志开关。

## 文档

- [支持文档](docs/SUPPORT.md)
- [安全政策](docs/SECURITY.md)
- [更新日志](docs/CHANGELOG.md)

## 配置项

| 配置项 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `disable_streaming` | 开关 | 开启 | 插件总开关。开启时启用插件并关闭流式输出；关闭时插件完全停用，行为与未安装本插件一致 |
| `allow_empty_output` | 开关 | 开启 | 允许模型返回空输出表示「本轮不回复」：关闭核心的空输出重试与备用切换，并清洗核心提示词块与核心工具描述中「不得返回空回复」类提示词（用户人设与其他插件不受影响） |
| `allow_model_quote` | 开关 | 关闭 | 允许模型引用消息：开启后随用户消息注入最近非 BOT 消息及区间内全部 BOT 消息的 ID 映射表，供 `quote_message_id` 使用；关闭时不注入 |
| `quote_recent_non_bot_count` | 整数 | 10 | 「允许模型引用消息」开启时，映射表包含的最近非 BOT 消息条数；这些消息区间内的 BOT 消息全部列出、不限制条数 |
| `suppress_policy` | 选项 | `always_suppress` | 直接输出的处理策略：`always_suppress` 始终丢弃 `LLM_RESULT`（模型不调用工具即可不回复）；`suppress_after_tool` 仅在本轮已通过工具发送后丢弃；`never_suppress` 不处理 |
| `clean_direct_output_prompt` | 开关 | 开启 | 是否按句子清洗核心提示词块与核心工具描述中「直接输出」「必须输出文本」类提示词；「不得返回空回复」类清洗由「允许空输出」控制，不受此项影响 |
| `inject_system_prompt` | 开关 | 开启 | 是否追加要求模型使用工具的提示词 |
| `custom_system_prompt` | 文本 | 内置提示词 | 注入提示词的内容，默认已填入内置提示词，可直接修改；清空后回退为内置提示词 |
| `reply_with_mention` | 三态 | 跟随 | 回复时 @ 发送人：跟随 AstrBot 配置 / 开 / 关 |
| `reply_with_quote` | 三态 | 跟随 | 回复时引用发送人消息：跟随 AstrBot 配置 / 开 / 关 |
| `log_tool_call` | 开关 | 关闭 | 记录工具调用、拦截日志以及清洗掉的句子，便于排查模型是否绕过工具、清洗是否误伤 |

## 实现说明

1. `initialize()` 先检查总开关：关闭时不注册任何工具并直接返回；开启时通过 `context.add_llm_tools()` 注册 `reply_to_user`，`terminate()` 中移除，重载插件不会残留旧实例。
2. `@filter.on_llm_request` 在请求发出前工作（总开关关闭时直接返回）：
   - 设置 `event.set_extra("enable_streaming", False)`，`internal.py` 会读取该 extra 覆盖全局流式配置。
   - 只清洗 AstrBot 核心自身注入的提示词块（`tool_use_instructions`、`safety_instructions`、`skills_instructions`、`genui_instructions`、`live_mode_instructions`），删除命中规则的「直出 / 必须输出文本」句子；用户人设（`persona_instructions`）与其他插件的文本原样保留。规则都要求句子里带有直出、空回复或工具语境的标记，普通指令（如「必须用中文回答」）不会被删；开启日志可看到具体删掉了哪些句子。
   - 同样清洗核心内置工具的 description（例如内置 `send_message_to_user` 描述中的「可以直接输出」）；用户的插件工具与 MCP 工具不动。工具对象由全局工具管理器共享，改写时复制一份再替换，不影响后续请求。
   - 把提示词追加到 `req.system_prompt`。
   - 若 `req.func_tool` 为空则新建只含 `reply_to_user` 的工具集，缺少该工具时补入，因为 `_plugin_tool_fix` 可能按启用插件列表过滤掉本插件工具。
   - 当「允许空输出」开启时设置 `req.allow_empty_model_output = True`，让运行器把空输出视为合法的「安静结束」，不重试也不切换到备用提供商；同时在清洗中追加「不得返回空回复」规则（如 You MUST NOT return an empty response），因为这类要求与空回复直接冲突。
3. 工具 handler 用 `_build_chain` 组装消息链：
   - @ 语法：在消息正文里写 `@{"At": "UID"}`（JSON 形状的内联标记），会被就地替换成对应的 `At(UID)`，因此 @ 可出现在**任意消息**的句中任意位置（不再有单独的 `at_uids` 参数）。该标记形状特殊，普通文本（邮箱、价格、@昵称等）几乎不可能误触发；不合法或不是 `{"At": ...}` 的 `@ {...}` 片段按原样保留为文本。
   - 正文 @ 与自动 @ **并存不冲突**：`reply_with_mention`（三态，群聊有效）仍会在首条消息开头 @ 发送人；若正文里已经 @ 过发送人，则不重复 @。
   - `quote_message_id`：可选参数，由**「允许模型引用消息」**（`allow_model_quote`）控制——开启时才解析并使用（同时提供可用的 ID 映射表），关闭时忽略。每条消息可引用各自的消息：`messages` 中某项写成 `{text, quote_message_id}` 即让该条单独引用，优先于顶层 `quote_message_id`。若未提供任何显式 ID，则回到 `reply_with_quote`：开启时引用发送人消息，关闭时不引用。引用**不跨调用继承**——每次调用的引用只取决于本次参数。
   - 由于 AstrBot 不会把平台消息 ID 传给模型，另设开关「允许模型引用消息」（`allow_model_quote`，默认关）。开启时从消息历史取「最近 N 条非 BOT 消息」（N 由 `quote_recent_non_bot_count` 决定，默认 10）及「这些消息跨度区间内的全部 BOT 消息」（不限制条数），生成 `<message_ids>` 映射表（id / 时间 / 发送者 UID / 内容），以 `TextPart(...).mark_as_temp()` 作为用户消息的附加内容注入，模型据此填写 `quote_message_id`；该表不写入会话历史。关闭时不注入。
   - 组装完成后 `await event.send(...)`；同时维护 `_send_message_to_user_current_session_plain_texts` 供内置回复阶段去重。
4. `@filter.on_decorating_result`（总开关关闭时直接返回）在发送前按策略 `event.clear_result()`。结果被清空后 `respond` 阶段因 `result is None` 直接返回，模型直出的文本不会发出。
5. `@filter.on_agent_done` 在 AstrBot 提交会话历史前对齐上下文：移除本轮被丢弃的模型直出文本，并把工具已发送的文本（`@{"At": "UID"}` 记为 `@UID`）写入一条 assistant 消息；后续轮次只看到真正发出去的内容。

## 已知限制

- 无法强制模型必须调用工具：`tool_choice` 不在 `ProviderRequest` 上，插件无法从钩子把它设为 `required`，只能依靠提示词与结果拦截约束。
- 清洗只作用于核心提示词块与核心工具 description：用户人设、其他插件与 MCP 的文本不受影响；工具的 JSON Schema 参数说明、MCP 服务端内部文案也不在清洗范围内。若发现误删，可开启 `log_tool_call` 查看被删句子，或关闭「清洗直出提示词」。
- 流式模式下模型文本一经生成即下发，无法拦截，因此总开关与「关闭流式输出」合并为同一项：要工作就必须关闭流式。
- 若模型既不调用工具也不产生文本，本轮不会有任何回复；插件已关闭 AstrBot 对空输出的重试与备用提供商切换，因此不会因「回复为空」而反复请求模型。

## 许可证

本项目基于 **GNU Affero General Public License v3.0 (AGPL-3.0)** 发布。

```
aastrbot_plugin_tool_reply - 使模型调用工具返回自己想返回的内容
Copyright (C) 2025 K_PU

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License
along with this program.  If not, see <https://www.gnu.org/licenses/>.
```