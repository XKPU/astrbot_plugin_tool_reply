"""Strip prompts that ask the model to answer directly."""

from __future__ import annotations

import re

# Zero-width split after a sentence delimiter, so each fragment keeps its own
# delimiter and the surviving fragments can be joined back unchanged.
_SENTENCE_SPLIT = re.compile(r"(?<=[.;。；\n])")

# XML-style tags that wrap the prompt blocks AstrBot core injects itself (tool
# guidance, safety mode, skills, GenUI, live mode). Cleaning is limited to these
# blocks so user personas and other plugins' instructions are never touched.
# Persona blocks (persona_instructions) are deliberately excluded.
CORE_PROMPT_TAGS = (
    "tool_use_instructions",
    "safety_instructions",
    "skills_instructions",
    "genui_instructions",
    "live_mode_instructions",
)

_CORE_BLOCK_RE = re.compile(
    r"<(?P<tag>" + "|".join(CORE_PROMPT_TAGS) + r")>.*?</(?P=tag)>",
    re.DOTALL,
)


def strip_direct_output_prompts(
    text: str, patterns: tuple[str, ...]
) -> tuple[str, list[str]]:
    """Remove sentences that ask the model to output text directly.

    Matching runs per sentence against each pattern, so prompt rewording keeps
    working as long as the wording carries the same meaning.

    Args:
        text: System prompt assembled by AstrBot and other plugins.
        patterns: Regular expressions that identify a direct-output sentence.

    Returns:
        A pair of the prompt without the matched sentences and the removed
        sentences themselves. The input is returned unchanged when it is empty
        or no pattern is usable.
    """
    if not text or not patterns:
        return text, []

    try:
        matcher = re.compile("|".join(f"(?:{p})" for p in patterns), re.IGNORECASE)
    except re.error:
        return text, []

    kept: list[str] = []
    removed: list[str] = []
    for part in _SENTENCE_SPLIT.split(text):
        (removed if matcher.search(part) else kept).append(part)

    cleaned = "".join(kept)
    cleaned = re.sub(r"[ \t]+\n", "\n", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip(), [part.strip() for part in removed if part.strip()]


def strip_core_prompt_sentences(
    text: str, patterns: tuple[str, ...]
) -> tuple[str, list[str]]:
    """Strip matching sentences only inside AstrBot core's own prompt blocks.

    Only the text inside core tags listed in CORE_PROMPT_TAGS is processed, so
    user personas and other plugins' instructions are left byte-for-byte intact.

    Args:
        text: System prompt assembled by core, the user, and plugins.
        patterns: Regular expressions that identify a sentence to remove.

    Returns:
        A pair of the prompt with matched core sentences removed and the removed
        sentences themselves. Text outside core blocks is never modified.
    """
    if not text or not patterns:
        return text, []

    removed_all: list[str] = []

    def _clean_block(match: re.Match[str]) -> str:
        cleaned, removed = strip_direct_output_prompts(match.group(0), patterns)
        removed_all.extend(removed)
        return cleaned

    return _CORE_BLOCK_RE.sub(_clean_block, text), removed_all
