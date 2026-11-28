"""Shared constants of the tool reply plugin."""

REPLY_TOOL_NAME = "reply_to_user"

# Event extra holding how many replies the tool already delivered.
EXTRA_SENT_COUNT = "_tool_reply_sent_count"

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

# Tri-state follow options for the At / quote reply settings.
FOLLOW_ASTRBOT = "follow"
TRI_STATE_VALUES = (FOLLOW_ASTRBOT, "on", "off")
