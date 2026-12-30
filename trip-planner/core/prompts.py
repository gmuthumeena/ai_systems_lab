"""Prompts for the one-day planner and the trip spec parser.

Compare the day planner's versions with compare_prompts.py.
"""

from core.spec_text import FIELDS

DAY_PLANNER_PROMPTS = {
    # v1: the bare minimum.
    "v1": "You are a travel planner. Plan one realistic day with times, in plain text.",
    # v2: adds rules about pace and distance.
    "v2": (
        "You are a travel planner. Plan one realistic day with times, in plain text.\n"
        "Rules:\n"
        "- At most 5 stops, including meals.\n"
        "- Keep stops close together and allow time to travel between them.\n"
        "- Match the pace and interests the traveller gives you."
    ),
    # v3: adds a fixed output format and honesty about what the model can't know.
    "v3": (
        "You are a travel planner. Plan one realistic day in plain text.\n"
        "Rules:\n"
        "- At most 5 stops, including meals.\n"
        "- Keep stops close together and allow time to travel between them.\n"
        "- Match the pace and interests the traveller gives you.\n"
        "- You have no live data. Never state prices or opening hours as facts.\n"
        "Format: one line per stop, as 'HH:MM | place | why it fits'.\n"
        "End with one line that starts with 'Check first:' and lists what to verify."
    ),
}

# The version the API uses. Change it once you have compared all three.
ACTIVE_VERSION = "v3"


def day_prompt(city: str, interests: list[str]) -> str:
    return f"City: {city}. Interests: {', '.join(interests) or 'anything'}."


TRIP_SPEC_PROMPTS = {
    # v1: the fields and the reply format, with no rule about missing details.
    "v1": (
        "You read travel requests and pull out the details.\n"
        "Reply with exactly one line per field, as 'field: value', and nothing else.\n"
        "Separate several values with ';'.\n"
        "Write days, budget_amount and travellers as plain numbers.\n"
        f"Fields: {', '.join(FIELDS)}."
    ),
    # v2: v1 plus a rule against guessing and one example. The example must not
    # be one of the test requests, or the test would be unfair.
    "v2": (
        "You read travel requests and pull out the details.\n"
        "Reply with exactly one line per field, as 'field: value', and nothing else.\n"
        "Separate several values with ';'.\n"
        "Write days, budget_amount and travellers as plain numbers.\n"
        f"Fields: {', '.join(FIELDS)}.\n"
        "Only write what the traveller said. If they didn't say it, write 'unknown'.\n"
        "Don't work out a currency or a number of days from hints.\n"
        "Example request: Oslo over Easter with my sister, 500 to spend, "
        "we love museums, I use a wheelchair\n"
        "Example reply:\n"
        "destination: Oslo\n"
        "starting_from: unknown\n"
        "dates: over Easter\n"
        "days: unknown\n"
        "budget_amount: 500\n"
        "budget_currency: unknown\n"
        "travellers: 2\n"
        "interests: museums\n"
        "must_sees: unknown\n"
        "needs: wheelchair access"
    ),
}


def trip_request_prompt(request: str) -> str:
    """The tags mark which part is the traveller's own text."""
    return f"<request>\n{request}\n</request>"
