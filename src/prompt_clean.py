"""Strip prompts that ask the model to answer directly."""

from __future__ import annotations

import re

# Zero-width split after a sentence delimiter, so each fragment keeps its own
# delimiter and the surviving fragments can be joined back unchanged.
_SENTENCE_SPLIT = re.compile(r"(?<=[.;。；\n])")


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
