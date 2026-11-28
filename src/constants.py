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
DEFAULT_PROMPT_CLEAN_PATTERNS = (
    r"\bempty\s+response\b",
    r"\b(?:output|reply|respond|answer)\s+directly\b",
    r"\bno\s+need\s+to\s+use\s+(?:this|the)\s+tool\b",
    r"\bprovide\s+a\s+brief\s+explanatory\s+message\b",
    r"(?:must|need\s+to|have\s+to|should|always|never|必须|需要|务必|总是)"
    r"[^.;。；\n]{0,100}"
    r"(?:reply|respond|answer|output|say|explain|summari[sz]e|回复|回答|输出|说明|总结)",
    r"(?:reply|respond|answer|output|say|explain|summari[sz]e|回复|回答|输出|说明|总结)"
    r"[^.;。；\n]{0,100}"
    r"(?:must|need\s+to|have\s+to|should|always|never|必须|需要|务必|总是)",
    r"直接(?:输出|回复|回答)",
    r"无需使用(?:该|此|这个)?工具",
)

# Tri-state follow options for the At / quote reply settings.
FOLLOW_ASTRBOT = "follow"
TRI_STATE_VALUES = (FOLLOW_ASTRBOT, "on", "off")
