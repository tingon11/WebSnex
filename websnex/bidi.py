# WebSnex — client WebDriver BiDi.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Client WebDriver BiDi minimo (W3C) verso Firefox avviato con --remote-debugging-port.

Un thread legge il websocket: le risposte sbloccano chi aspetta in call(), gli
eventi vanno alla callback on_event(method, params) (chiamata da quel thread).
"""
from __future__ import annotations

import itertools
import json
import threading
import time
from typing import Callable

from websockets.sync.client import connect
from .i18n import tr


class BiDiError(Exception):
    pass


class BiDi:
    def __init__(self, port: int, on_event: Callable[[str, dict], None],
                 on_closed: Callable[[], None] | None = None) -> None:
        self.url = f"ws://127.0.0.1:{port}/session"
        self.on_event = on_event
        self.on_closed = on_closed
        self._ids = itertools.count(1)
        self._pending: dict[int, list] = {}
        self._lock = threading.Lock()
        self._ws = None
        self._ready = threading.Event()
        self._error: Exception | None = None
        self.closed = False

    def connect(self, timeout: float = 40.0) -> None:
        """Attende che Firefox apra la porta BiDi e si collega."""
        threading.Thread(target=self._run, args=(timeout,), daemon=True, name="bidi").start()
        if not self._ready.wait(timeout + 5) or self._error:
            raise BiDiError(tr("Firefox non risponde su {url}: {x}", url=self.url, x=self._error or 'tempo scaduto'))

    def _run(self, timeout: float) -> None:
        deadline = time.monotonic() + timeout
        while True:
            try:
                ws_cm = connect(self.url, max_size=None, open_timeout=5, ping_interval=None)
                break
            except Exception as e:  # noqa: BLE001 - Firefox non ancora pronto
                if time.monotonic() > deadline:
                    self._error = e
                    self._ready.set()
                    return
                time.sleep(0.4)
        with ws_cm as ws:
            self._ws = ws
            self._ready.set()
            try:
                for raw in ws:
                    msg = json.loads(raw)
                    if "id" in msg and msg.get("type") in ("success", "error"):
                        with self._lock:
                            slot = self._pending.pop(msg["id"], None)
                        if slot:
                            slot[1] = msg
                            slot[0].set()
                    elif msg.get("type") == "event":
                        try:
                            self.on_event(msg.get("method", ""), msg.get("params", {}))
                        except Exception:  # noqa: BLE001 - un evento mal gestito non chiude la connessione
                            pass
            except Exception:  # noqa: BLE001 - connessione chiusa (browser chiuso)
                pass
        self.closed = True
        with self._lock:
            for slot in self._pending.values():
                slot[1] = {"type": "error", "error": "closed", "message": "connessione chiusa"}
                slot[0].set()
            self._pending.clear()
        if self.on_closed:
            self.on_closed()

    def call(self, method: str, params: dict | None = None, timeout: float = 60.0) -> dict:
        if self._ws is None or self.closed:
            raise BiDiError("non collegato")
        cid = next(self._ids)
        slot = [threading.Event(), None]
        with self._lock:
            self._pending[cid] = slot
        self._ws.send(json.dumps({"id": cid, "method": method, "params": params or {}}))
        if not slot[0].wait(timeout):
            with self._lock:
                self._pending.pop(cid, None)
            raise BiDiError(tr("{method}: nessuna risposta entro {timeout:.0f} s", method=method, timeout=timeout))
        msg = slot[1]
        if msg.get("type") == "error":
            raise BiDiError(f"{method}: {msg.get('error')} {msg.get('message', '')}".strip())
        return msg.get("result", {})

    def close(self) -> None:
        try:
            if self._ws is not None:
                self._ws.close()
        except Exception:  # noqa: BLE001
            pass
