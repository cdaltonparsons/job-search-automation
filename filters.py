import re

_PROVIDENCE_METRO = {
    "providence", "cranston", "warwick", "pawtucket", "woonsocket",
    "north providence", "east providence", "central falls", "johnston",
    "north smithfield", "smithfield", "lincoln", "cumberland",  # all lowercase: matched against .lower()
    # MA border towns ~30mi
    "attleboro", "north attleborough", "taunton", "fall river", "new bedford",
    "mansfield", "norton", "seekonk", "rehoboth", "swansea",
    # CT border
    "putnam", "plainfield",
    # state abbreviations that indicate RI/nearby MA/CT
    " ri", ", ri", " r.i.", "rhode island",
}

# Location strings that signal a non-US job we don't want
_NON_US_SIGNALS = {
    "london", "uk", "u.k.", "united kingdom", "england",
    "germany", "deutschland", "berlin", "munich", "münchen", "hamburg", "frankfurt",
    "amsterdam", "netherlands", "france", "paris",
    "spain", "madrid", "barcelona",
    "australia", "sydney", "melbourne",
    "canada", "toronto", "vancouver",
    "india", "bangalore", "bengaluru", "hyderabad",
    "singapore", "hong kong", "japan", "tokyo",
    "ireland", "dublin",
    "poland", "warsaw", "krakow",
    "portugal", "lisbon",
    "sweden", "stockholm",
    "norway", "oslo",
    "denmark", "copenhagen",
    "switzerland", "zurich",
    "austria", "vienna",
    "europe", "apac", "emea",
    # Latin America — many "remote" roles are restricted to residents there
    "latin america", "latam", "south america", "central america",
    "brazil", "brasil", "são paulo", "sao paulo",
    "argentina", "buenos aires",
    "mexico", "méxico", "cdmx", "guadalajara", "monterrey",
    "colombia", "bogota", "bogotá", "medellin", "medellín",
    "chile", "santiago", "peru", "perú", "uruguay", "montevideo",
    "costa rica", "ecuador", "venezuela", "guatemala", "bolivia", "paraguay",
}

# Match whole words only, so "india" doesn't hit "Indiana" and "uk" doesn't hit "Milwaukee".
# (?<!\w) / (?!\w) work like \b but also handle signals ending in punctuation, like "u.k.".
# Longest first, so "united kingdom" is tried before shorter overlapping signals.
_NON_US_PATTERN = re.compile(
    r"(?<!\w)(?:"
    + "|".join(re.escape(s) for s in sorted(_NON_US_SIGNALS, key=len, reverse=True))
    + r")(?!\w)"
)

# US place names that contain a non-US signal as a whole word. They're removed before
# the non-US check — otherwise "Remote - New England" would be rejected for "england".
_US_LOOKALIKES = ("new england", "new mexico", "new london")


def _is_acceptable_location(job: dict) -> bool:
    """
    Return True if the job passes our location rules:
    - Remote jobs are OK as long as they don't signal a non-US location.
    - Non-remote jobs are OK only if the location is within the Providence metro (~30mi).
    - Jobs with no location info pass through (we can't be sure they're wrong).
    """
    location = (job.get("location") or "").lower().strip()
    is_remote = bool(job.get("remote"))

    # No location info — let it through
    if not location or location in ("", "remote"):
        return True

    # Check for non-US signals regardless of remote flag
    signal_text = location
    for lookalike in _US_LOOKALIKES:
        signal_text = signal_text.replace(lookalike, "")
    if _NON_US_PATTERN.search(signal_text):
        return False

    if is_remote:
        # Remote + no non-US signal → keep
        return True

    # On-site or hybrid — must be in Providence metro
    return any(metro in location for metro in _PROVIDENCE_METRO)


def filter_jobs(
    jobs: list[dict],
    min_score: int = 5,
    require_remote: bool = False,
    keywords: list[str] | None = None,
    location_filter: bool = True,
) -> list[dict]:
    """Filter jobs by score, remote flag, keywords, and location rules."""
    results = []
    for job in jobs:
        score = job["relevance_score"]
        if score is not None and score < min_score:
            continue
        if require_remote and not job["remote"]:
            continue
        if keywords:
            text = f"{job['title']} {job['description'] or ''}".lower()
            if not any(kw.lower() in text for kw in keywords):
                continue
        if location_filter and not _is_acceptable_location(job):
            continue
        results.append(job)
    return results
