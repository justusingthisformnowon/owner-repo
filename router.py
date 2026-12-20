CODING_KEYWORDS = (
    "code",
    "coding",
    "python",
    "bug",
    "fehler",
    "test",
    "skript",
    "programm",
)
RESEARCH_KEYWORDS = (
    "research",
    "recherche",
    "aktuell",
    "web",
    "suche",
    "information",
)


def categorize(task):
    lowered = task.lower()
    if any(keyword in lowered for keyword in CODING_KEYWORDS):
        return "coding"
    if any(keyword in lowered for keyword in RESEARCH_KEYWORDS):
        return "research"
    return "general"


def select_provider(task, providers):
    category = categorize(task)
    available = [
        provider
        for provider in providers
        if provider["configured"] and provider["name"] != "mock"
    ]
    if not available:
        return {"provider": "mock", "category": category}
    for provider in available:
        if category in provider["capabilities"]:
            return {"provider": provider["name"], "category": category}
    return {"provider": available[0]["name"], "category": category}
