"""Match a spoken name to a saved contact.

Speech recognition often mishears names ("money" for "mani"). Aliases fix
known mishearings, and fuzzy matching catches the rest.
"""

from __future__ import annotations

from dataclasses import dataclass

from rapidfuzz import fuzz, process

MATCH_THRESHOLD = 80


@dataclass(frozen=True)
class ContactMatch:
    name: str
    number: str
    exact: bool


def find_contact(
    spoken: str,
    contacts: dict[str, str],
    aliases: dict[str, str] | None = None,
    threshold: int = MATCH_THRESHOLD,
) -> ContactMatch | None:
    """Return the best matching contact, or None if nothing is close enough."""
    aliases = aliases or {}
    spoken = spoken.lower().strip()
    if not spoken or not contacts:
        return None

    if spoken in contacts:
        return ContactMatch(spoken, contacts[spoken], exact=True)

    canonical = aliases.get(spoken)
    if canonical in contacts:
        return ContactMatch(canonical, contacts[canonical], exact=True)

    # Fuzzy match against contact names and known mishearings together.
    choices = list(contacts) + [a for a, target in aliases.items() if target in contacts]
    best = process.extractOne(spoken, choices, scorer=fuzz.WRatio, score_cutoff=threshold)
    if best is None:
        return None
    name = aliases.get(best[0], best[0])
    return ContactMatch(name, contacts[name], exact=False)
