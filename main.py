"""Tool-based reply plugin (entry point)."""

from __future__ import annotations

import copy
import json
import re

from astrbot.api import AstrBotConfig, FunctionTool, ToolSet, logger
from astrbot.api.agents import ContextWrapper, Message, TextPart
from astrbot.api.event import AstrMessageEvent, MessageChain, filter
from astrbot.api.message_components import At, Plain, Reply
from astrbot.api.platform import MessageType
from astrbot.api.provider import LLMResponse, ProviderRequest
from astrbot.api.star import Context, Star, register
from astrbot.core.agent.input import PlainInput
from astrbot.core.agent.runtime import AgentInput, AgentPermissions

from .src import tools as tool_defs
from .src.constants import (
    ALLOW_EMPTY_OUTPUT_CONFIG,
    ALLOW_QUOTE_CONFIG,
    DEFAULT_EMPTY_OUTPUT_CLEAN_PATTERNS,
    DEFAULT_PROMPT_CLEAN_PATTERNS,
    DEFAULT_RECENT_NON_BOT_COUNT,
    DEFAULT_SUPPRESS_POLICY,
    DEFAULT_SYSTEM_PROMPT,
    EXTRA_SENT_COUNT,
    EXTRA_SENT_TEXTS,
    FOLLOW_ASTRBOT,
    POLICY_AFTER_TOOL,
    POLICY_ALWAYS,
    POLICY_NEVER,
    POLICY_VALUES,
    RECENT_NON_BOT_COUNT_CONFIG,
    REMIND_WITHOUT_TOOL_CONFIG,
    REMINDER_PROMPT,
    REMINDER_TURN_EXTRA,
    REPLY_TOOL_NAME,
    RUN_CONTEXT_EXTRA,
    SENT_TEXTS_EXTRA,
    SILENT_REASON_EXTRA,
    SILENT_TOOL_NAME,
    SILENT_TURN_EXTRA,
    TRI_STATE_VALUES,
)
from .src.prompt_clean import strip_core_prompt_sentences, strip_direct_output_prompts

# metadata.yaml overrides the decorator name in the star registry, so lookups
# must use the metadata name. The version is a fallback for the rare case where
# the registry entry is unavailable.
# Inline mention token: @{"At": "UID"} in message text. The JSON-like shape makes
# an accidental match in ordinary prose (e-mails, prices, @user names) practically
# impossible; a candidate that does not parse as such an object stays literal text.
_AT_TOKEN_RE = re.compile(r"@\{[^{}\n]{1,200}\}")

PLUGIN_NAME = "astrbot_plugin_tool_reply"
PLUGIN_VERSION = "1.2.6"


def _parse_at_token(token: str) -> str | None:
    """Return the UID of an @{"At": "UID"} token, or None if it is not one.

    Args:
        token: Text matched by _AT_TOKEN_RE, including the leading @ and braces.

    Returns:
        The stripped UID string, or None when the token is not a valid mention.
    """
    inner = token[2:-1].strip()
    # Tolerate Chinese-IME punctuation (curly quotes, full-width colon).
    inner = (
        inner.replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\uff1a", ":")
    )
    try:
        data = json.loads("{" + inner + "}")
    except (ValueError, TypeError):
        return None
    if not isinstance(data, dict) or len(data) != 1:
        return None
    uid = data.get("At")
    if isinstance(uid, bool) or not isinstance(uid, (str, int)):
        return None
    return str(uid).strip() or None


def _strip_at_tokens(text: str) -> str:
    """Remove every valid @{"At": "UID"} token from text.

    Args:
        text: Message text that may contain mention tokens.

    Returns:
        The text with valid mention tokens removed; other text is untouched.
    """
    return _AT_TOKEN_RE.sub(
        lambda match: (
            "" if _parse_at_token(match.group(0)) is not None else match.group(0)
        ),
        text,
    )


def _render_at_tokens(text: str) -> str:
    """Replace every valid @{"At": "UID"} token with @UID.

    Args:
        text: Message text that may contain mention tokens.

    Returns:
        The text with valid mention tokens rendered as @UID; other text is
        untouched.
    """
    return _AT_TOKEN_RE.sub(
        lambda match: (
            f"@{uid}"
            if (uid := _parse_at_token(match.group(0))) is not None
            else match.group(0)
        ),
        text,
    )


@register(
    PLUGIN_NAME,
    "K_PU",
    "让模型通过调用工具来发送回复内容，而不是直接输出文本",
    PLUGIN_VERSION,
)
class ToolReplyPlugin(Star):
    def __init__(self, context: Context, config: AstrBotConfig | None = None):
        super().__init__(context)
        self.config = config or {}
        self._tool = None
        self._silent_tool = None

    def _enabled(self) -> bool:
        """Return whether the master switch keeps the plugin active."""
        return bool(self.config.get("disable_streaming", True))

    async def initialize(self) -> None:
        manager = self.context.get_llm_tool_manager()
        manager.remove_func(REPLY_TOOL_NAME)
        manager.remove_func(SILENT_TOOL_NAME)
        self._tool = None
        self._silent_tool = None
        if not self._enabled():
            logger.info("Tool reply is disabled by the master switch; skipped.")
            return

        tools = tool_defs.build_tools()
        for tool in tools:
            if tool.name == REPLY_TOOL_NAME:
                tool.handler = self.reply_to_user
                self._tool = tool
            elif tool.name == SILENT_TOOL_NAME:
                tool.handler = self.stay_silent
                self._silent_tool = tool

        self.context.add_llm_tools(*tools)
        logger.info("Registered tools: %s, %s", REPLY_TOOL_NAME, SILENT_TOOL_NAME)

    async def terminate(self) -> None:
        manager = self.context.get_llm_tool_manager()
        manager.remove_func(REPLY_TOOL_NAME)
        manager.remove_func(SILENT_TOOL_NAME)

    def _policy(self) -> str:
        """Return the configured policy for direct model output."""
        policy = self.config.get("suppress_policy", DEFAULT_SUPPRESS_POLICY)
        return policy if policy in POLICY_VALUES else DEFAULT_SUPPRESS_POLICY

    def _system_prompt(self) -> str:
        """Return the prompt fragment injected into every LLM request."""
        custom = str(self.config.get("custom_system_prompt", "") or "").strip()
        if custom:
            return custom
        return DEFAULT_SYSTEM_PROMPT

    def _clean_tool_descriptions(
        self, tool_set: ToolSet, patterns: tuple[str, ...]
    ) -> ToolSet:
        """Return a tool set whose descriptions lost their direct-output wording.

        The tool objects live in the global tool manager, so every rewritten
        tool is a shallow copy; mutating the originals would leak the change
        into later sessions.

        Args:
            tool_set: Tool set attached to the current request.
            patterns: Regular expressions that identify sentences to strip.

        Returns:
            A new tool set, sharing untouched tool objects with the input.
        """
        tools: list[FunctionTool] = []
        for tool in tool_set.tools:
            # Leave plugin-owned and MCP tools alone; only core tools are rewritten.
            owner = getattr(tool, "handler_module_path", None)
            if tool.name.startswith("mcp__") or (
                owner and not owner.startswith("astrbot.")
            ):
                tools.append(tool)
                continue
            description = getattr(tool, "description", "") or ""
            cleaned, removed = strip_direct_output_prompts(description, patterns)
            if not removed:
                tools.append(tool)
                continue
            if self.config.get("log_tool_call", False):
                logger.info(
                    "Cleaned %s direct-output sentence(s) from tool %s: %s",
                    len(removed),
                    tool.name,
                    " | ".join(sentence[:120] for sentence in removed),
                )
            rewritten = copy.copy(tool)
            rewritten.description = cleaned
            tools.append(rewritten)
        return ToolSet(tools=tools)

    def _follow_astrbot(self, event: AstrMessageEvent, key: str) -> bool:
        """Read a platform setting from the AstrBot config for this session."""
        try:
            setting = self.context.get_config(umo=event.unified_msg_origin)
        except Exception:  # noqa: BLE001 - fall back to the plain config section
            setting = None
        section = setting.get("platform_settings", {}) if setting else {}
        return bool(section.get(key, False))

    def _tri_state(self, name: str, event: AstrMessageEvent, fallback: str) -> bool:
        """Resolve a follow/on/off option into a boolean."""
        value = self.config.get(name, FOLLOW_ASTRBOT)
        if value not in TRI_STATE_VALUES:
            value = FOLLOW_ASTRBOT
        if value == "on":
            return True
        if value == "off":
            return False
        return self._follow_astrbot(event, fallback)

    def _build_chain(
        self,
        event: AstrMessageEvent,
        text: str,
        quote_id: str | None = None,
        leading_uids: list[str] | None = None,
    ) -> MessageChain:
        """Build one message chain with inline mentions and an optional quote.

        Args:
            event: Message event of the current request.
            text: Plain reply text for this bubble; `@{"At": "UID"}` becomes a mention.
            quote_id: Message ID to quote on this bubble, or None for no quote.
            leading_uids: UIDs mentioned at the top of this bubble, each on its
                own line before the text.

        Returns:
            The assembled message chain.
        """
        parts: list = []
        cursor = 0
        for match in _AT_TOKEN_RE.finditer(text):
            uid = _parse_at_token(match.group(0))
            if uid is None:
                continue
            if match.start() > cursor:
                parts.append(Plain(text[cursor : match.start()]))
            parts.append(At(qq=uid))
            cursor = match.end()
        if cursor < len(text):
            parts.append(Plain(text[cursor:]))

        if leading_uids:
            # Unplaced mentions lead the bubble on their own line.
            prefix = [At(qq=uid) for uid in leading_uids]
            parts = prefix + ([Plain("\n")] if parts else []) + parts
        if not parts:
            parts = [Plain(text)]

        if quote_id:
            parts.insert(0, Reply(id=quote_id))
        return MessageChain(chain=parts)

    async def reply_to_user(
        self,
        event: AstrMessageEvent,
        messages: list[str] | str,
        quote_message_id: str | None = None,
    ) -> str:
        """Send reply messages to the current chat.

        Args:
            event: Message event of the current request.
            messages: Reply texts, one message bubble per item; write
                `@{"At": "UID"}` in the text to @mention a user at that spot.
            quote_message_id: Default message ID to quote when auto-quote
                (reply_with_quote) is enabled; a per-item quote in `messages` takes
                precedence. Each message may quote a different message; nothing is
                inherited across calls.

        Returns:
            A short confirmation understood by the model.
        """
        raw_items = messages if isinstance(messages, list) else [messages]
        # Each message is (text, per-message quote hint). A dict item may carry its
        # own quote_message_id so every bubble can quote a different message.
        parsed: list[tuple[str, str | None]] = []
        for item in raw_items:
            hint = None
            if isinstance(item, dict):
                text = item.get("text", "")
                hint = item.get("quote_message_id") or item.get("quote")
            else:
                text = item
            if isinstance(text, str) and text.strip():
                parsed.append((text, str(hint).strip() if hint else None))
        if not parsed:
            return "No content was sent: the messages list was empty."
        texts = [text for text, _ in parsed]

        # Mentions come from the text itself (`@{"At": "UID"}`). The automatic @
        # sender still happens at the top of the first bubble, unless the sender is
        # already mentioned by the text (then do not @ twice).
        mentioned = {
            uid
            for text in texts
            for match in _AT_TOKEN_RE.finditer(text)
            if (uid := _parse_at_token(match.group(0))) is not None
        }
        unplaced: list[str] = []
        auto_mention = (
            event.get_message_type() != MessageType.FRIEND_MESSAGE
            and self._tri_state("reply_with_mention", event, "reply_with_mention")
        )
        if auto_mention:
            sender = str(event.get_sender_id())
            if sender not in mentioned:
                unplaced.append(sender)

        # An explicit quote_message_id is controlled by allow_model_quote, not by
        # reply_with_quote: each message picks its own target (per-item hint, then
        # the call default). reply_with_quote only supplies the default sender
        # message quote when no explicit ID is given. Nothing is inherited from
        # earlier calls.
        allow_quote = bool(self.config.get(ALLOW_QUOTE_CONFIG, False))
        auto_quote = self._tri_state("reply_with_quote", event, "reply_with_quote")
        default_quote = (
            str(quote_message_id).strip() if allow_quote and quote_message_id else None
        )

        sent = 0
        for index, (text, item_quote) in enumerate(parsed):
            explicit = item_quote if allow_quote else None
            if explicit:
                quote = explicit
            elif default_quote:
                quote = default_quote
            elif auto_quote:
                quote = event.message_obj.message_id
            else:
                quote = None
            # Unplaced mentions only lead the first bubble.
            try:
                chain = self._build_chain(
                    event,
                    text,
                    quote,
                    unplaced if index == 0 else None,
                )
                await event.send(chain)
            except Exception as exc:  # noqa: BLE001 - report send failures to the model
                logger.error("Failed to send tool reply: %s", exc)
                return f"Failed to send reply: {exc}"
            sent += 1
            # The built-in deduplication stage compares plain text, so mentions
            # are dropped there; the chat context keeps them readable as @UID.
            delivered = event.get_extra(SENT_TEXTS_EXTRA, [])
            if isinstance(delivered, list):
                delivered.append(_strip_at_tokens(text).strip())
                event.set_extra(SENT_TEXTS_EXTRA, delivered)
            recorded = event.get_extra(EXTRA_SENT_TEXTS, [])
            if isinstance(recorded, list):
                recorded.append(_render_at_tokens(text).strip())
                event.set_extra(EXTRA_SENT_TEXTS, recorded)

        event.set_extra(EXTRA_SENT_COUNT, event.get_extra(EXTRA_SENT_COUNT, 0) + sent)
        if self.config.get("log_tool_call", False):
            logger.info(
                "Tool reply sent %s message(s), length=%s",
                sent,
                sum(len(text) for text in texts),
            )
        return f"Sent {sent} message(s) to the user."

    async def stay_silent(self, event: AstrMessageEvent, reason: str) -> None:
        """End this turn without sending anything to the user.

        Args:
            event: Message event of the current request.
            reason: Why nothing is sent; stored as this turn's assistant message.

        Returns:
            None so the agent loop ends without another model request.
        """
        event.set_extra(SILENT_REASON_EXTRA, str(reason).strip())
        event.set_extra(SILENT_TURN_EXTRA, True)
        return None

    @filter.on_llm_request()
    async def on_llm_request(self, event: AstrMessageEvent, req: ProviderRequest):
        """Prepare the request so replies can only leave through the tool."""
        if not self._enabled():
            return

        # Streaming deltas are sent as soon as they are generated, so the plugin
        # cannot drop them afterwards. This switch is also the master switch.
        event.set_extra("enable_streaming", False)

        # An empty model output is a valid "stay silent" outcome here, so stop the
        # runner from retrying empties or failing over to another provider.
        allow_empty = bool(self.config.get(ALLOW_EMPTY_OUTPUT_CONFIG, True))
        req.allow_empty_model_output = allow_empty

        # Prompts that ban an empty reply directly contradict allow_empty_output,
        # so they are removed while it is on. The broader direct-output cleaning
        # (which also drops "answer directly" wording) stays behind its own switch.
        # Cleaning is confined to core-injected blocks so user and plugin text
        # stays untouched.
        clean_direct = self.config.get("clean_direct_output_prompt", True)
        patterns = DEFAULT_EMPTY_OUTPUT_CLEAN_PATTERNS if allow_empty else ()
        if clean_direct:
            patterns += DEFAULT_PROMPT_CLEAN_PATTERNS
        if patterns:
            base, removed = strip_core_prompt_sentences(
                req.system_prompt or "", patterns
            )
            if removed and self.config.get("log_tool_call", False):
                logger.info(
                    "Cleaned %s core prompt sentence(s): %s",
                    len(removed),
                    " | ".join(sentence[:120] for sentence in removed),
                )
            req.system_prompt = base

        if self.config.get("inject_system_prompt", True):
            fragment = self._system_prompt()
            if fragment:
                req.system_prompt = f"{req.system_prompt}\n\n{fragment}".strip()

        if self._tool is not None:
            if req.func_tool is None:
                # The run had no tool set at all; create one so the model can
                # still deliver its reply through the tool.
                req.func_tool = ToolSet(tools=[self._tool])
            elif req.func_tool.get_tool(REPLY_TOOL_NAME) is None:
                req.func_tool.add_tool(self._tool)
        if self._silent_tool is not None:
            if req.func_tool is None:
                req.func_tool = ToolSet(tools=[self._silent_tool])
            elif req.func_tool.get_tool(SILENT_TOOL_NAME) is None:
                req.func_tool.add_tool(self._silent_tool)

        if patterns and req.func_tool is not None and req.func_tool.tools:
            req.func_tool = self._clean_tool_descriptions(req.func_tool, patterns)

        # Append a message-ID mapping table to the user message so the model can
        # actually fill quote_message_id. Controlled by its own switch rather than
        # reply_with_quote.
        if self.config.get(ALLOW_QUOTE_CONFIG, False):
            table = await self._build_message_id_table(event)
            if table:
                req.extra_user_content_parts.append(TextPart(text=table).mark_as_temp())

    async def _build_message_id_table(self, event: AstrMessageEvent) -> str:
        """Map recent message IDs, times, sender UIDs and content for quoting.

        The table lists the configured number of latest non-bot messages plus all
        bot messages that fall within that same interval, so the model can address
        any of them through the quote_message_id parameter.

        Args:
            event: Message event of the current request.

        Returns:
            A Markdown-style table, or an empty string when no history is present.
        """
        try:
            non_bot_count = int(
                self.config.get(
                    RECENT_NON_BOT_COUNT_CONFIG, DEFAULT_RECENT_NON_BOT_COUNT
                )
            )
        except (TypeError, ValueError):
            non_bot_count = DEFAULT_RECENT_NON_BOT_COUNT
        if non_bot_count <= 0:
            return ""
        mgr = getattr(self.context, "message_history_manager", None)
        if mgr is None:
            return ""
        try:
            history = await mgr.get(
                platform_id=event.get_platform_id(),
                user_id=event.unified_msg_origin,
                page_size=200,
            )
        except Exception as exc:  # noqa: BLE001 - history is best-effort context
            logger.warning("Failed to load message history for ID table: %s", exc)
            return ""

        # Newest first. Keep the configured number of non-bot messages, then
        # collect every bot message within the interval those messages span.
        records = sorted(
            (r for r in history if r.id is not None),
            key=lambda r: r.id,
            reverse=True,
        )
        non_bot: list = []
        for record in records:
            if str((record.content or {}).get("type", "user")).lower() == "bot":
                continue
            non_bot.append(record)
            if len(non_bot) >= non_bot_count:
                break
        if not non_bot:
            return ""
        oldest = non_bot[-1].id
        newest = non_bot[0].id
        # Every bot message within the span of those non-bot messages (no cap).
        bot_within = [
            record
            for record in records
            if oldest <= record.id <= newest
            and str((record.content or {}).get("type", "user")).lower() == "bot"
        ]

        def _text(record) -> str:
            parts = (record.content or {}).get("message", [])
            chunks: list[str] = []
            for part in parts if isinstance(parts, list) else []:
                part_type = str(part.get("type", "")).lower()
                if part_type == "plain":
                    chunks.append(str(part.get("text", "")))
                elif part_type == "at":
                    chunks.append(f"@{part.get('name') or part.get('user_id') or '?'}")
                elif part_type == "reply":
                    chunks.append("[Reply]")
                elif part_type:
                    chunks.append(f"[{part_type}]")
            text = " ".join(chunk for chunk in chunks if chunk).strip()
            text = " ".join(text.split())
            return text[:60] + "..." if len(text) > 60 else text

        rows = sorted(non_bot + bot_within, key=lambda r: r.id)
        lines = [
            "<message_ids>",
            "Recent messages you may quote via quote_message_id:",
            "| id | time | uid | content |",
            "| --- | --- | --- | --- |",
        ]
        for record in rows:
            stamp = (
                record.created_at.strftime("%m-%d %H:%M") if record.created_at else ""
            )
            uid = str(record.sender_id or "")
            content = _text(record).replace("|", "\\|")
            lines.append(f"| {record.id} | {stamp} | {uid} | {content} |")
        lines.append("</message_ids>")
        return "\n".join(lines)

    @filter.on_agent_begin()
    async def on_agent_begin(
        self, event: AstrMessageEvent, run_context: ContextWrapper
    ) -> None:
        """Expose this turn's working context to the retry hook.

        Args:
            event: Message event of the current request.
            run_context: Working messages of the running turn.
        """
        if self._enabled():
            event.set_extra(RUN_CONTEXT_EXTRA, run_context)

    @filter.on_llm_response()
    async def on_llm_response(
        self, event: AstrMessageEvent, response: LLMResponse
    ) -> None:
        """Ask the model again inside this turn when it used neither tool.

        A response without tool calls normally ends the turn, and its text is
        dropped. Steering the running turn with the reminder prompt asks again
        without delivering a user message or creating a new event for other
        plugins to process.

        Args:
            event: Message event of the current request.
            response: Model response that would otherwise end the turn.
        """
        if not self._enabled():
            return
        if not self.config.get(REMIND_WITHOUT_TOOL_CONFIG, True):
            return
        # Only a turn that drops every direct output leaves the user with nothing.
        if self._policy() != POLICY_ALWAYS:
            return
        if response.role != "assistant" or response.tools_call_name:
            return
        if event.get_extra(REMINDER_TURN_EXTRA):
            return
        # Any tool that already delivered something this turn counts as a reply,
        # including the core send tool and other plugins' tools.
        if (
            event.get_extra(EXTRA_SENT_COUNT, 0)
            or event.get_extra(SILENT_REASON_EXTRA)
            or event.get_extra(SENT_TEXTS_EXTRA)
        ):
            return

        run_context = event.get_extra(RUN_CONTEXT_EXTRA)
        turn = getattr(getattr(run_context, "context", None), "_output_turn", None)
        if turn is None:
            return
        receipt = turn.steer(
            AgentInput(
                event=event,
                permissions=AgentPermissions.from_event(event),
                content=[PlainInput(text=REMINDER_PROMPT)],
                send_to_user=bool(getattr(run_context.context, "send_to_user", True)),
            )
        )
        if receipt is None:
            return
        event.set_extra(REMINDER_TURN_EXTRA, True)
        # This text never reached the user, so it must not be stored either.
        messages = run_context.messages
        last = messages[-1] if messages else None
        if last is not None and last.role == "assistant" and not last.tool_calls:
            last._no_save = True

    @filter.on_agent_done(priority=1)
    async def on_agent_done(
        self,
        event: AstrMessageEvent,
        run_context: ContextWrapper,
        response: LLMResponse | None,
    ) -> None:
        """Write what the tools received into the turn's chat context.

        `reply_to_user` content and the `stay_silent` reason are the record of
        this turn: they replace the model's direct output whenever that output is
        dropped, and join it when the drop rule keeps it. AstrBot commits these
        working messages right after this hook, so the rewrite is what the
        conversation stores.

        Args:
            event: Message event of the current request.
            run_context: Working messages that become the stored conversation.
            response: Final model response; unused because the tools carry the reply.
        """
        if not self._enabled():
            return
        # A cancelled or failed run appends its own interruption notice, which
        # is part of the record and must stay in the context.
        if run_context.run_end_reason in ("cancelled", "error"):
            return

        sent = event.get_extra(EXTRA_SENT_TEXTS, [])
        texts = [
            text
            for text in (sent if isinstance(sent, list) else [])
            if isinstance(text, str) and text.strip()
        ]
        silent = str(event.get_extra(SILENT_REASON_EXTRA) or "").strip()
        # Either tool counts as a tool reply for the drop rule. Delivered texts
        # win over a reason because the user really received those messages.
        recorded = "\n".join(texts) if texts else silent
        policy = self._policy()
        drops_direct = (
            bool(silent)
            or policy == POLICY_ALWAYS
            or (policy == POLICY_AFTER_TOOL and bool(recorded))
        )

        messages = run_context.messages
        removed = False
        last = messages[-1] if messages else None
        if drops_direct and last is not None:
            if last.role == "assistant" and not last.tool_calls:
                messages.pop()
                removed = True
        if recorded:
            messages.append(Message(role="assistant", content=recorded))
        if event.get_extra(REMINDER_TURN_EXTRA):
            # The retry prompt is a transient nudge, not user input.
            for message in messages:
                if message.role != "user" or not isinstance(message.content, list):
                    continue
                if any(
                    isinstance(part, TextPart) and REMINDER_PROMPT in (part.text or "")
                    for part in message.content
                ):
                    message._no_save = True
        if self.config.get("log_tool_call", False):
            logger.info(
                "Context rewrite: recorded=%s, dropped direct output=%s",
                bool(recorded),
                removed,
            )

    @filter.on_decorating_result()
    async def on_decorating_result(self, event: AstrMessageEvent):
        """Drop the model text that was not delivered through the tool."""
        if not self._enabled():
            return
        if event.get_extra(SILENT_TURN_EXTRA):
            event.clear_result()
            return

        policy = self._policy()
        if policy == POLICY_NEVER:
            return
        if policy == POLICY_AFTER_TOOL and not event.get_extra(EXTRA_SENT_COUNT, 0):
            return

        result = event.get_result()
        if result is None or not result.chain:
            return
        if not result.is_llm_result():
            return
        if self.config.get("log_tool_call", False):
            logger.info("Suppressed direct model output: %s", result.get_plain_text())
        event.clear_result()

    @filter.on_using_llm_tool()
    async def on_using_llm_tool(
        self,
        event: AstrMessageEvent,
        tool: FunctionTool,
        tool_args: dict | None,
    ) -> None:
        """Flag a silent turn before its tool runs so later output is dropped."""
        if tool.name == SILENT_TOOL_NAME:
            event.set_extra(SILENT_TURN_EXTRA, True)
