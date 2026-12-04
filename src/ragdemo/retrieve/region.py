"""Region of the asker for fix2: the `asker_region` parameter, else simple rules on
the question text, else no region.

The contract is in ARCHITECTURE.md §2.31.
"""

from __future__ import annotations

import re
from typing import ClassVar

from ragdemo.ingest.raw import Region


class RegionRules:
    """Place names of each region, matched as whole words. A question that names
    places of both regions, or none, has no region."""

    PLACES: ClassVar[dict[Region, tuple[str, ...]]] = {
        "NI": (
            "Northern Ireland",
            "Northern Irish",
            "Belfast",
            "Derry",
            "Londonderry",
            "Lisburn",
            "Newry",
            "Omagh",
            "Armagh",
            "Enniskillen",
            "Coleraine",
            "Ballymena",
            "Craigavon",
            "Portadown",
            "Newtownabbey",
        ),
        "GB": (
            "Great Britain",
            "England",
            "English",
            "Scotland",
            "Scottish",
            "Wales",
            "Welsh",
            "London",
            "Manchester",
            "Birmingham",
            "Leeds",
            "Liverpool",
            "Sheffield",
            "Bristol",
            "Nottingham",
            "Leicester",
            "Newcastle",
            "Cardiff",
            "Swansea",
            "Glasgow",
            "Edinburgh",
            "Aberdeen",
            "Dundee",
        ),
    }
    # "NI" and "GB" are matched with their case only. "NI number" and "NI
    # contributions" mean National Insurance, not Northern Ireland.
    CODES: ClassVar[dict[Region, str]] = {
        "NI": r"\bNI\b(?! (?:number|contribution))",
        "GB": r"\bGB\b",
    }

    @classmethod
    def detect(cls, question: str) -> Region | None:
        """The one region that the question names, else `None`."""
        found = [
            region
            for region, places in cls.PLACES.items()
            if re.search(cls.CODES[region], question)
            or re.search(
                r"\b(?:" + "|".join(map(re.escape, places)) + r")\b",
                question,
                re.IGNORECASE,
            )
        ]
        return found[0] if len(found) == 1 else None

    @classmethod
    def asker(cls, question: str, asker_region: Region | None) -> Region | None:
        """The region of the asker: the parameter first, else the question."""
        return asker_region if asker_region is not None else cls.detect(question)
