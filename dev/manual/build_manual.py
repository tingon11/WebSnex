# WebSnex — costruzione dei manuali: docs/manual/<lingua>/MANUAL.md dai testi in dev/manual/src/<lingua>.md
"""Nei testi sorgente:

    [[Salva configurazione]]      -> «Save settings» (etichetta dell'interfaccia nella lingua, senza simboli iniziali)
    [[=Prove]]                    -> Evidence (senza virgolette)
    [[terms:1]] [[terms:2]]       -> pulsanti Accetto / Rifiuto del disclaimer
    [[lang]]                      -> nome della lingua (English, Deutsch...)
    {IMG}                         -> ../img/<lingua>

Le etichette vengono da websnex/i18n_strings.py: il manuale usa le stesse parole dell'interfaccia.

    python build_manual.py <cartella del progetto> <cartella dei sorgenti>
"""
from __future__ import annotations

import os
import re
import sys

PROJECT = sys.argv[1]
SRC = sys.argv[2]
sys.path.insert(0, PROJECT)
from websnex import i18n, terms  # noqa: E402

TOKEN = re.compile(r"\[\[(=?)([^\]]+)\]\]")
GLYPHS = re.compile(r"^[^\w«(]+", re.UNICODE)


def label(key: str) -> str:
    text = i18n.tr(key)
    return GLYPHS.sub("", text).strip()


def slug(text: str) -> str:
    """Come gui/manual.py: minuscole, via la punteggiatura, spazi -> trattini."""
    t = re.sub(r"[*`_]|\[([^\]]*)\]\([^)]*\)", lambda m: m.group(1) or "", text).strip().lower()
    t = re.sub(r"[^\w\- ]", "", t)
    return t.replace(" ", "-")


def fix_toc(md: str) -> str:
    """Le voci dell'indice «N. [titolo](#...)» puntano all'ancora vera del capitolo «## N. ...»."""
    heads = {m.group(1): slug(m.group(0)[3:]) for m in re.finditer(r"^## (\d+)\. .*$", md, re.M)}
    return re.sub(r"^(\d+)\. \[(.*?)\]\(#[^)]*\)",
                  lambda m: f"{m.group(1)}. [{m.group(2)}](#{heads.get(m.group(1), '')})", md, flags=re.M)


def build(code: str) -> None:
    src = os.path.join(SRC, code + ".md")
    if not os.path.isfile(src):
        return
    i18n.set_language(code)
    with open(src, encoding="utf-8") as fh:
        md = fh.read()
    missing = []

    def rep(m):
        raw, key = m.group(1), m.group(2)
        if key.startswith("terms:"):
            text = terms.labels(code)[int(key[6:])]
        elif key == "lang":
            text = i18n.LANGUAGES[code]
        else:
            if code != "it" and key not in i18n.STRINGS:
                missing.append(key)
            text = label(key)
        return text if raw else f"«{text}»"

    md = TOKEN.sub(rep, md).replace("{IMG}", f"../img/{code}")
    md = fix_toc(md)
    out = os.path.join(PROJECT, "docs", "manual", code, "MANUAL.md")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(md)
    print(code, len(md), "caratteri", ("· etichette senza traduzione: " + ", ".join(sorted(set(missing)))) if missing else "")


for code in i18n.LANGUAGES:
    build(code)
