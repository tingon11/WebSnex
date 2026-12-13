# WebSnex — traduzioni.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Traduzioni dell'interfaccia e dei report.

I testi nel codice sono in italiano e passano da tr():

    tr("Casi")                                  -> "Cases" in inglese
    tr("Caso {n} creato", n="2026/01")          -> segnaposto con str.format

Le traduzioni stanno nei moduli i18n_strings*.py (una riga per testo, una colonna per lingua,
nell'ordine di ORDER). Se un testo non è tradotto si usa l'italiano.
"""
from __future__ import annotations

from .i18n_strings import ORDER, STRINGS

LANGUAGES = {
    "it": "Italiano", "en": "English", "de": "Deutsch", "fr": "Français", "es": "Español",
    "nl": "Nederlands", "pl": "Polski", "el": "Ελληνικά", "sq": "Shqip",
}
_current = "it"


def set_language(code: str) -> None:
    global _current
    _current = code if code in LANGUAGES else "it"


def language() -> str:
    return _current


def tr(text: str, **kw) -> str:
    if _current != "it":
        row = STRINGS.get(text)
        if row:
            t = row[ORDER.index(_current)]
            if t:
                text = t
    return text.format(**kw) if kw else text
