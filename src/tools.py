"""LLM tool definitions for delivering replies through a tool call."""

from __future__ import annotations

from astrbot.api import FunctionTool

from .constants import REPLY_TOOL_NAME, SILENT_TOOL_DESCRIPTION, SILENT_TOOL_NAME


class ReplyToUserFunctionTool(FunctionTool):
    """Dedicated tool subclass so the handler is bound to this plugin."""


class StaySilentFunctionTool(FunctionTool):
    """Dedicated tool subclass so the handler is bound to this plugin."""


def build_tools() -> list[FunctionTool]:
    """Build the reply delivery tool and the silent turn tool.

    Returns:
        The reply tool followed by the silent turn tool.
    """
    return [
        ReplyToUserFunctionTool(
            name=REPLY_TOOL_NAME,
            description=(
                "Send reply text to the user. Every user-visible answer must go "
                "through this tool; text output directly is discarded. One item per "
                'message bubble. Write @{"At": "UID"} in message text to '
                "@mention a user there; use quote_message_id to quote a message."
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
                            'different message. Write @{"At": "UID"} anywhere in a '
                            "message to @mention that user at that spot."
                        ),
                        "items": {
                            "anyOf": [
                                {"type": "string"},
                                {
                                    "type": "object",
                                    "properties": {
                                        "text": {"type": "string"},
                                        "quote_message_id": {"type": "string"},
                                    },
                                    "required": ["text"],
                                },
                            ]
                        },
                        "minItems": 1,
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
        ),
        StaySilentFunctionTool(
            name=SILENT_TOOL_NAME,
            description=SILENT_TOOL_DESCRIPTION,
            parameters={
                "type": "object",
                "properties": {
                    "reason": {
                        "type": "string",
                        "description": (
                            "Why this turn stays silent; stored as the assistant "
                            "message of this turn in the chat context."
                        ),
                    },
                },
                "required": ["reason"],
            },
        ),
    ]
