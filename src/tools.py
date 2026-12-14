"""LLM tool definitions for delivering replies through a tool call."""

from __future__ import annotations

from astrbot.api import FunctionTool

from .constants import REPLY_TOOL_NAME


class ReplyToUserFunctionTool(FunctionTool):
    """Dedicated tool subclass so the handler is bound to this plugin."""


def build_tools() -> list[FunctionTool]:
    """Build the reply delivery tool.

    Returns:
        A list holding the single reply tool instance.
    """
    return [
        ReplyToUserFunctionTool(
            name=REPLY_TOOL_NAME,
            description=(
                "Send reply text to the user. Every user-visible answer must go "
                "through this tool; text output directly is discarded. One item per "
                "message bubble. Use at_uids to @mention users and quote_message_id "
                "to quote a message."
            ),
            parameters={
                "type": "object",
                "properties": {
                    "messages": {
                        "type": "array",
                        "description": (
                            "Reply messages to send, in order. Each item is either a "
                            "plain string, or an object {text, quote_message_id} where "
                            "quote_message_id lets that single message quote a "
                            "different message."
                        ),
                        "items": {
                            "type": ["string", "object"],
                            "properties": {
                                "text": {"type": "string"},
                                "quote_message_id": {"type": "string"},
                            },
                            "required": ["text"],
                        },
                        "minItems": 1,
                    },
                    "at_uids": {
                        "type": "array",
                        "description": (
                            "UIDs to @mention inline in the messages. Put @{N} or "
                            "{N} (0-based index into this list) anywhere in a message "
                            "to place that mention at that exact spot; a UID with no "
                            "placeholder is mentioned at the start of the message. "
                            "Works in group chats."
                        ),
                        "items": {"type": "string"},
                    },
                    "quote_message_id": {
                        "type": "string",
                        "description": (
                            "Optional default message ID to quote. Requires the plugin's "
                            "allow_model_quote switch. Use an ID from the <message_ids> "
                            "table (recent messages: id/time/uid/content); a per-message "
                            "quote_message_id inside messages takes precedence, so each "
                            "message can quote a different one."
                        ),
                    },
                },
                "required": ["messages"],
            },
        )
    ]
