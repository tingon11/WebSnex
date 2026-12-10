# WebSnex — finestra della sessione.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Finestra di controllo della sessione di acquisizione, accanto al browser forense.

Il browser (Firefox isolato) e' una finestra a parte; da qui l'operatore fissa le
prove: istantanee, sorgente, annotazioni. In basso scorre il registro di audit del caso.
"""
from __future__ import annotations

import time
import tkinter as tk

import customtkinter as ctk

from . import frameless, theme
from .widgets import Card, StatCard, button

WIDTH, HEIGHT = 470, 760


class SessionWindow(ctk.CTkToplevel):
    def __init__(self, app, acq) -> None:
        super().__init__(app)
        self.app = app
        self.acq = acq
        self.fonts = app.fonts
        self.title("WebSnex · sessione di acquisizione")
        self.minsize(420, 560)
        x = max(self.winfo_screenwidth() - WIDTH - 24, 0)
        self.geometry(f"{WIDTH}x{HEIGHT}+{x}+40")
        self.after(250, lambda: theme.set_icon(self))        # CTkToplevel rimette la sua icona dopo 200 ms
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(5, weight=1)
        self._done = False
        self._build()
        self.after(60, lambda: frameless.style_titlebar(self, theme.BG, theme.TEXT_SOFT, theme.BORDER))
        self._tick()

    def _build(self) -> None:
        f = self.fonts
        head = ctk.CTkFrame(self, fg_color=theme.BG, corner_radius=0)
        head.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 0))
        ctk.CTkLabel(head, text="WEBSNEX / SESSIONE", anchor="w", font=f.caption, text_color=theme.TEXT_FAINT,
                     height=14).pack(anchor="w")
        row = ctk.CTkFrame(head, fg_color="transparent")
        row.pack(fill="x")
        ctk.CTkLabel(row, text="Acquisizione", anchor="w", font=f.page).pack(side="left")
        self.state_label = ctk.CTkLabel(row, text="avvio…", font=f.bold, text_color=theme.TEXT_SOFT)
        self.state_label.pack(side="right")
        self.state_dot = ctk.CTkLabel(row, text="●", font=(theme.mono_font(), 12), text_color=theme.WARN)
        self.state_dot.pack(side="right", padx=(0, 6))
        self.case_label = ctk.CTkLabel(head, text="", anchor="w", font=f.small, text_color=theme.TEXT_DIM)
        self.case_label.pack(anchor="w")

        stats = ctk.CTkFrame(self, fg_color="transparent")
        stats.grid(row=1, column=0, sticky="ew", padx=12, pady=(10, 0))
        self.c_evidence = StatCard(stats, "Prove fissate", f)
        self.c_requests = StatCard(stats, "Richieste HTTP", f)
        self.c_time = StatCard(stats, "Durata", f)
        self.c_evidence.value.configure(text_color=theme.OK)
        for i, c in enumerate((self.c_evidence, self.c_requests, self.c_time)):
            c.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else theme.GAP, 0))
            stats.grid_columnconfigure(i, weight=1, uniform="s")

        nav = Card(self, "Indirizzo", f)
        nav.grid(row=2, column=0, sticky="ew", padx=12, pady=(theme.GAP, 0))
        nav.body.grid_columnconfigure(0, weight=1)
        self.url = ctk.CTkEntry(nav.body, placeholder_text="https://…", height=30, font=f.mono)
        self.url.grid(row=0, column=0, sticky="ew")
        self.url.bind("<Return>", lambda _e: self._go())
        self.btn_go = button(nav.body, "Apri", self._go, primary=True, width=70)
        self.btn_go.grid(row=0, column=1, padx=(theme.GAP, 0))

        act = Card(self, "Fissa una prova", f)
        act.grid(row=3, column=0, sticky="ew", padx=12, pady=(theme.GAP, 0))
        for i in range(2):
            act.body.grid_columnconfigure(i, weight=1, uniform="a")
        s = self.acq.s
        self.actions = []
        specs = [
            ("▣  Istantanea visibile", lambda: self.acq.screenshot(False), s.shot_visible),
            ("▤  Istantanea pagina intera", lambda: self.acq.screenshot(True), s.shot_full_page),
            ("‹›  Sorgente della pagina", self.acq.save_html, s.save_html),
            ("✎  Annotazione", None, True),
        ]
        for i, (text, fn, enabled) in enumerate(specs):
            cmd = self._note if fn is None else (lambda fn=fn: self.app.run_bg(fn))
            b = button(act.body, text, cmd, height=34)
            b.grid(row=i // 2, column=i % 2, sticky="ew", padx=(0 if i % 2 == 0 else theme.GAP, 0),
                   pady=(0 if i < 2 else theme.GAP, 0))
            if not enabled:
                b.configure(state="disabled")
            else:
                self.actions.append(b)
        self.note_entry = ctk.CTkEntry(act.body, placeholder_text="testo dell'annotazione, poi Invio", height=30,
                                       font=f.body)
        self.note_entry.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(theme.GAP, 0))
        self.note_entry.bind("<Return>", lambda _e: self._note())

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=4, column=0, sticky="ew", padx=12, pady=(theme.GAP, 0))
        self.btn_stop = button(bar, "■  Chiudi e sigilla la sessione", self._stop, danger=True, height=36)
        self.btn_stop.pack(side="left", fill="x", expand=True)
        self.btn_folder = button(bar, "Apri cartella", lambda: self.app.open_dir(self.acq.case_dir), height=36)
        self.btn_folder.pack(side="left", padx=(theme.GAP, 0))
        self.btn_report = button(bar, "⎙  Report PDF", self.app.make_report, height=36)   # compare a sessione sigillata

        log = Card(self, "Registro di audit", f)
        log.grid(row=5, column=0, sticky="nsew", padx=12, pady=(theme.GAP, 12))
        log.body.grid_columnconfigure(0, weight=1)
        log.body.grid_rowconfigure(0, weight=1)
        self.console = ctk.CTkTextbox(log.body, font=(theme.mono_font(), 11), wrap="word", fg_color=theme.INPUT,
                                      text_color=theme.TEXT_SOFT)
        self.console.grid(row=0, column=0, sticky="nsew")
        for tag, color in (("err", theme.ERR), ("warn", theme.WARN), ("ok", theme.OK)):
            self.console.tag_config(tag, foreground=color)
        self.console.configure(state="disabled")
        self.top_var = tk.BooleanVar(value=True)
        ctk.CTkSwitch(log.body, text="Sempre in primo piano", variable=self.top_var, font=f.small,
                      command=self._topmost).grid(row=1, column=0, sticky="w", pady=(theme.GAP, 0))
        self._topmost()
        self._enable(False)

    # ------------------------------------------------------------------ azioni
    def _topmost(self) -> None:
        self.attributes("-topmost", bool(self.top_var.get()))

    def _go(self) -> None:
        url = self.url.get().strip()
        if url and self.acq.running:
            self.app.run_bg(lambda: self.acq.navigate(url))

    def _note(self) -> None:
        text = self.note_entry.get().strip()
        if not text:
            self.note_entry.focus_set()
            return
        self.note_entry.delete(0, "end")
        self.app.run_bg(lambda: self.acq.note(text))

    def _stop(self) -> None:
        if self.acq.running and not self.acq.stopping:
            self.btn_stop.configure(state="disabled")
            self.app.run_bg(self.acq.stop)

    def _on_close(self) -> None:
        if self._done or not self.acq.custody:
            self.app.session_closed()
            self.destroy()
        else:
            self._stop()

    def _enable(self, on: bool) -> None:
        state = "normal" if on else "disabled"
        for b in self.actions + [self.btn_go, self.btn_stop]:
            b.configure(state=state)

    # ------------------------------------------------------------------ dall'acquisizione (thread dell'interfaccia)
    def write(self, line: str, kind: str = "") -> None:
        self.console.configure(state="normal")
        self.console.insert("end", line + "\n", kind or None)
        self.console.see("end")
        self.console.configure(state="disabled")

    def set_stats(self, stats: dict) -> None:
        self.c_evidence.set(stats.get("evidence", 0))
        self.c_requests.set(stats.get("requests", 0))

    def set_state(self, state: str) -> None:
        if state == "running":
            self.state_dot.configure(text_color=theme.OK)
            self.state_label.configure(text="in corso", text_color=theme.TEXT)
            self.case_label.configure(text=self.acq.case_dir)
            self._enable(True)
        elif state == "stopping":
            self.state_dot.configure(text_color=theme.WARN)
            self.state_label.configure(text="chiusura…", text_color=theme.TEXT_SOFT)
            self._enable(False)
        else:
            self._done = True
            self.state_dot.configure(text_color=theme.TEXT_FAINT)
            self.state_label.configure(text="sigillata" if state == "stopped" else "non avviata",
                                       text_color=theme.TEXT_SOFT)
            self._enable(False)
            self.set_stats({"evidence": self.acq.evidence, "requests": self.acq.requests})
            if state == "stopped":
                self.btn_stop.pack_forget()
                self.btn_report.configure(fg_color=theme.BTN, hover_color=theme.BTN_HOVER, text_color=theme.BTN_TEXT)
                self.btn_report.pack(side="left", fill="x", expand=True, before=self.btn_folder)

    def _tick(self) -> None:
        if not self.winfo_exists():
            return
        if self.acq.running and self.acq.started_at:
            d = int(time.time() - self.acq.started_at)
            self.c_time.set(f"{d // 3600:d}:{d % 3600 // 60:02d}:{d % 60:02d}")
            self.c_requests.set(self.acq.requests)
        self.after(500, self._tick)
