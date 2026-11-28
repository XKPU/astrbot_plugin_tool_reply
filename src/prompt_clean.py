"""Strip prompts that ask the model to answer directly."""

from __future__ import annotations

import re

# Zero-width split after a sentence delimiter, so each fragment keeps its own
# delimiter and the surviving fragments can be joined back unchanged.
_SENTENCE_SPLIT = re.compile(r"(?<=[.;。；\n])")


def strip_direct_output_prompts(text: str, patterns: tuple[str, ...]) -> str:
    """Remove sentences that ask the model to output text directly.

    Matching runs per sentence against each pattern, so prompt rewording keeps
    working as long as the wording carries the same meaning.

    Args:
        text: System prompt assembled by AstrBot and other plugins.
        patterns: Regular expressions that identify a direct-output sentence.

    Returns:
        The prompt without the matched sentences. The input is returned as-is
        when it is empty or no pattern is usable.
    """
    if not text or not patterns:
        return text

    try:
        matcher = re.compile("|".join(f"(?:{p})" for p in patterns), re.IGNORECASE)
    except re.error:
        return text

    kept = [part for part in _SENTENCE_SPLIT.split(text) if not matcher.search(part)]
    cleaned = "".join(kept)
    cleaned = re.sub(r"[ \t]+\n", "\n", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()
