import json
import anthropic

from ai.common import FAST_MODEL, response_text

client = anthropic.Anthropic()

SYSTEM_PROMPT = """You are a job listing data extractor. You'll receive the content of a web page
(visible text or raw HTML) that should be a single job listing. Extract its structured data.

If the page is NOT a job listing — for example a sign-in wall, a "too many requests" page,
a captcha, or an error page — set is_job_listing to false and leave the other fields empty.

If a field cannot be determined, use an empty string for strings, false for booleans,
and null for salary."""

# Structured outputs: the API guarantees the reply is valid JSON matching this schema,
# so no more "Expecting value: line 1 column 1" errors from prose or ```json fences.
JOB_SCHEMA = {
    "type": "object",
    "properties": {
        "is_job_listing": {"type": "boolean"},
        "title": {"type": "string"},
        "company": {"type": "string"},
        "location": {"type": "string"},
        "description": {"type": "string"},
        "salary": {"anyOf": [{"type": "string"}, {"type": "null"}]},
        "remote": {"type": "boolean"},
    },
    "required": ["is_job_listing", "title", "company", "location", "description", "salary", "remote"],
    "additionalProperties": False,
}


def extract_job_from_html(page_content: str, url: str = "") -> dict:
    """Extract job fields from a page's visible text (preferred) or raw HTML using Claude.

    Returns a raw job dict. Raises ValueError if the page isn't a job listing
    or the reply can't be parsed.
    """
    response = client.messages.create(
        model=FAST_MODEL,
        max_tokens=4096,  # full descriptions can run long; truncated JSON fails to parse
        thinking={"type": "disabled"},
        system=SYSTEM_PROMPT,
        output_config={"format": {"type": "json_schema", "schema": JOB_SCHEMA}},
        messages=[{
            "role": "user",
            "content": f"URL: {url}\n\nPage content:\n{page_content[:10000]}"
        }]
    )
    if response.stop_reason == "max_tokens":
        raise ValueError("Reply was cut off at max_tokens before the JSON finished")

    raw = response_text(response.content)
    try:
        result = json.loads(raw)
    except json.JSONDecodeError as e:
        # Show the start of what Claude actually said, so failures are diagnosable.
        raise ValueError(f"Reply wasn't valid JSON ({e}). Reply began: {raw[:120]!r}") from e

    if not result.pop("is_job_listing", True):
        raise ValueError("Page isn't a job listing (likely a sign-in wall or rate-limit page)")

    result["url"] = url
    result["source"] = "playwright"
    return result
