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
                "Deliver reply text to the user. You MUST use this tool for every "
                "user-visible answer: text you output directly is discarded. "
                "Call it once per message bubble; split long answers into several "
                "calls and keep each message natural."
            ),
            parameters={
                "type": "object",
                "properties": {
                    "messages": {
                        "type": "array",
                        "description": (
                            "Reply messages to send, in order. Each item becomes one "
                            "separate message bubble."
                        ),
                        "items": {"type": "string"},
                        "minItems": 1,
                    }
                },
                "required": ["messages"],
            },
        )
    ]
