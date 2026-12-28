"""Shared constants of the tool reply plugin."""

REPLY_TOOL_NAME = "reply_to_user"

# Tool that ends a turn without sending anything to the user.
SILENT_TOOL_NAME = "stay_silent"

# Event extra holding how many replies the tool already delivered.
EXTRA_SENT_COUNT = "_tool_reply_sent_count"

# Event extra holding the texts this plugin delivered, in send order. It stays
# separate from the shared extra because AstrBot also records its own sends
# there, and only tool-sent texts may replace the dropped direct output.
EXTRA_SENT_TEXTS = "_tool_reply_sent_texts"

# Event extra that the built-in respond stage uses for duplicate detection.
SENT_TEXTS_EXTRA = "_send_message_to_user_current_session_plain_texts"

POLICY_AFTER_TOOL = "suppress_after_tool"
POLICY_ALWAYS = "always_suppress"
POLICY_NEVER = "never_suppress"
POLICY_VALUES = (POLICY_AFTER_TOOL, POLICY_ALWAYS, POLICY_NEVER)

DEFAULT_SYSTEM_PROMPT = (
    "[Reply delivery rule]\n"
    f"Call the `{REPLY_TOOL_NAME}` tool for every user-visible reply; any text "
    "written without calling it is discarded before it reaches the user.\n"
    f"When this turn needs no answer, call `{SILENT_TOOL_NAME}` with the reason so "
    "the silence is recorded in the chat context; ending a turn without either tool "
    "is not a valid outcome.\n"
    "You can split longer answers into multiple calls. After a call succeeds, do "
    "not repeat the same content in your final text."
)

# Direct-output policy default: always drop model text so the model may stay silent.
DEFAULT_SUPPRESS_POLICY = POLICY_ALWAYS

# Fallback rules for stripping prompts that ask the model to output text
# directly. They match wording features instead of full sentences, so a prompt
# rewrite keeps working as long as the meaning survives; users can override the
# whole list from the plugin config.
#
# Every rule keeps a direct-output or empty-reply marker, and the "must answer
# around tool calls" rule also demands a tool mention in the same sentence.
# Plain instructions such as "You must answer in Chinese" or "Always reply in a
# friendly tone" therefore survive.
DEFAULT_PROMPT_CLEAN_PATTERNS = (
    # Empty-reply bans.
    r"\bempty\s+(?:response|repl(?:y|ies)|answer|message)s?\b",
    r"空(?:回复|响应|消息)",
    # "Answer the user directly" style.
    r"\b(?:output|reply|respond|answer)\s+(?:it\s+)?directly\b",
    r"\bdirectly\s+(?:to\s+the\s+user|in\s+your\s+(?:reply|response|answer))\b",
    r"\bno\s+need\s+to\s+use\s+(?:this|the)\s+tool\b",
    r"\bwithout\s+(?:calling|using)\s+(?:a|any|the)\s+tool\b",
    r"直接(?:输出|回复|回答)",
    r"无需(?:使用|调用)(?:该|此|这个)?工具",
    # "Must output text around tool calls" style.
    r"(?=[^.;。；\n]*(?:tool|tools|工具))"
    r"(?:(?:must|need\s+to|have\s+to|before\s+calling|after\s+the\s+tool|after\s+calling)"
    r"[^.;。；\n]{0,120}"
    r"(?:summari[sz]e|explain|message|output|say|说明|总结|解释|输出)"
    r"|(?:summari[sz]e|explain|message|output|say|说明|总结|解释|输出)"
    r"[^.;。；\n]{0,120}"
    r"(?:must|need\s+to|have\s+to|before\s+calling|after\s+the\s+tool|after\s+calling))",
)

# Config key controlling whether the model may return an empty response.
ALLOW_EMPTY_OUTPUT_CONFIG = "allow_empty_output"

# Config keys for exposing recent message IDs so the model can quote messages.
ALLOW_QUOTE_CONFIG = "allow_model_quote"
RECENT_NON_BOT_COUNT_CONFIG = "quote_recent_non_bot_count"
DEFAULT_RECENT_NON_BOT_COUNT = 10

# Rules that only remove "never return an empty reply" bans. They are always
# applied while allow_empty_output is on, even when the broader direct-output
# cleaning is disabled, because such bans directly contradict an empty reply.
DEFAULT_EMPTY_OUTPUT_CLEAN_PATTERNS = (
    # English: empty response / reply / answer / message bans, including
    # "you MUST NOT return an empty response" and "do not produce an empty answer".
    r"\bempty\s+(?:response|repl(?:y|ies)|answer|message)s?\b",
    # "return/reply/produce an empty message/reply/answer/response".
    r"\b(?:return|returning|reply|replying|respond|responding|produce|producing)"
    r"\s+(?:with\s+)?(?:an?\s+)?empty\s+(?:message|response|repl(?:y|ies)|answer)s?\b",
    # Chinese: 空回复 / 空响应 / 空消息.
    r"空(?:回复|响应|消息)",
    # Chinese: 不要/禁止 + (返回|回复|输出) ... 空.
    r"(?:不要|禁止|切勿|不可)(?:返回|回复|输出|给出)[^。；;\n]{0,12}空",
    # Chinese: 不能/不得 ... 空回复/空响应/空消息.
    r"(?:不能|不得|不应|不可)[^。；;\n]{0,12}空(?:回复|响应|消息)",
)

# Tri-state follow options for the At / quote reply settings.
FOLLOW_ASTRBOT = "follow"
TRI_STATE_VALUES = (FOLLOW_ASTRBOT, "on", "off")

SILENT_TOOL_DESCRIPTION = (
    "Call this tool to end the turn without sending anything to the user. Pass "
    "the reason in `reason`; it becomes the assistant message of this turn in "
    "the chat context, so later turns know why nothing was said. Do not call "
    f"`{REPLY_TOOL_NAME}` in the same turn."
)

# Event extras written by the silent tool: the recorded reason and the flag
# that drops every output emitted around the call.
SILENT_REASON_EXTRA = "_silent_reply_reason"
SILENT_TURN_EXTRA = "_silent_turn"

# Config key and prompt for the single in-turn retry sent to a model that ended
# its response without calling either tool.
REMIND_WITHOUT_TOOL_CONFIG = "remind_without_tool"
REMINDER_PROMPT = (
    f"You must call `{REPLY_TOOL_NAME}` or `{SILENT_TOOL_NAME}`. "
    f"Use `{REPLY_TOOL_NAME}` to send your answer to the user, or "
    f"`{SILENT_TOOL_NAME}` with the reason when this turn needs no answer. "
    "Text written directly is discarded."
)

# Event extras of the retry: the running turn's working context and whether the
# retry prompt was already sent in this turn.
RUN_CONTEXT_EXTRA = "_tool_reply_run_context"
REMINDER_TURN_EXTRA = "_tool_reply_reminded"
