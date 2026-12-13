# WebSnex — catena di custodia.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Registro di audit del caso (audit.jsonl) e hash dei file.

Un solo registro per caso: ogni sessione lo riapre e continua la catena da dove era arrivata.

Ogni riga e' un evento JSON con numero progressivo, ora UTC e locale, e l'hash
SHA-256 della riga precedente (`prev`): la riga stessa e' chiusa dal suo hash
(`hash` = SHA-256 di prev + JSON canonico dell'evento senza `hash`). Togliere,
spostare o modificare una riga rompe la catena, e verify() lo segnala.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
from datetime import datetime, timezone
from .i18n import tr

GENESIS = "0" * 64


def now() -> tuple[str, str]:
    """(UTC ISO 8601 con millisecondi, ora locale ISO 8601 con fuso)."""
    utc = datetime.now(timezone.utc)
    return (utc.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
            utc.astimezone().isoformat(timespec="milliseconds"))


def file_hashes(path: str, algos: tuple[str, ...] = ("sha256",)) -> dict[str, str]:
    hs = {a: hashlib.new(a) for a in algos}
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            for h in hs.values():
                h.update(chunk)
    return {a: h.hexdigest() for a, h in hs.items()}


def _canonical(entry: dict) -> bytes:
    return json.dumps(entry, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


class Custody:
    def __init__(self, path: str, chained: bool = True, allow_sealed: bool = False) -> None:
        # caso sigillato (seal.json accanto al registro): il registro non si riapre piu' in scrittura
        if not allow_sealed and os.path.isfile(os.path.join(os.path.dirname(os.path.abspath(path)), "seal.json")):
            raise RuntimeError(tr("Il caso è sigillato: il suo registro di audit non accetta altre operazioni."))
        self.path = path
        self.chained = chained
        self.seq = 0
        self.prev = GENESIS
        self._lock = threading.Lock()
        self.common: dict = {}                 # campi ripetuti su ogni riga (sessione, operatore)
        if os.path.isfile(path):               # caso gia' aperto: la catena riprende dall'ultima riga
            with open(path, encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        last = json.loads(line)
                        self.seq = last.get("seq", self.seq)
                        self.prev = last.get("hash", self.prev)
        self._f = open(path, "a", encoding="utf-8")

    def add(self, event: str, **details) -> dict:
        with self._lock:
            self.seq += 1
            utc, local = now()
            entry = {"seq": self.seq, "utc": utc, "local": local, "event": event, **self.common, **details}
            if self.chained:
                entry["prev"] = self.prev
                entry["hash"] = hashlib.sha256(self.prev.encode() + _canonical(entry)).hexdigest()
                self.prev = entry["hash"]
            self._f.write(json.dumps(entry, ensure_ascii=False) + "\n")
            self._f.flush()
            os.fsync(self._f.fileno())
            return entry

    @property
    def closed(self) -> bool:
        return self._f.closed

    def close(self) -> None:
        with self._lock:
            if not self._f.closed:
                self._f.close()


def verify(path: str) -> tuple[bool, str]:
    """Ricalcola la catena: (True, "n eventi integri") oppure (False, dove si rompe)."""
    prev = GENESIS
    n = 0
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            entry = json.loads(line)
            got = entry.pop("hash", None)
            if entry.get("prev") != prev:
                return False, tr("riga {n}: collegamento alla riga precedente non valido", n=n)
            if hashlib.sha256(prev.encode() + _canonical(entry)).hexdigest() != got:
                return False, tr("riga {n}: contenuto modificato", n=n)
            prev = got
    return True, tr("{n} eventi integri", n=n)
