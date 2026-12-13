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
from ..i18n import tr

WIDTH, HEIGHT = 470, 860

FULL_PAGE_NOTICE = ("Attenzione: se la pagina è a scorrimento infinito (Facebook, Instagram, X…) viene acquisito "
                    "solo il contenuto già caricato, fino al punto in cui hai scrollato. Ciò che il sito non ha "
                    "ancora caricato non compare: per acquisire di più, scorri prima la pagina fin dove serve.\n"
                    "Durante l'acquisizione la pagina scorre da sola: non usare il browser fino al termine.")
VIDEO_NOTICE = ("Acquisizione video: la pagina si ricarica e il video riparte dall'inizio. Se non parte da solo, "
                "premi play nel browser. Se il video è un file diretto viene salvato l'originale; altrimenti viene "
                "registrato (video e audio) fino alla fine o finché premi «Ferma registrazione». "
                "Non cambiare pagina durante la registrazione.")
PICK_NOTICE = ("La pagina contiene più video: nel browser clicca sul riquadro giallo del video da acquisire. "
               "Poi la pagina si ricarica e il video scelto riparte dall'inizio.")
VIDEO_LABEL, VIDEO_STOP_LABEL = "▶  Acquisisci video della pagina", "■  Ferma registrazione video"


class SessionWindow(ctk.CTkToplevel):
    def __init__(self, app, acq) -> None:
        super().__init__(app)
        self.app = app
        self.acq = acq
        self.fonts = app.fonts
        self.title(tr("WebSnex · caso {case_number} · sessione di acquisizione", case_number=acq.s.case_number))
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
        ctk.CTkLabel(head, text=tr("WEBSNEX / SESSIONE"), anchor="w", font=f.caption, text_color=theme.TEXT_FAINT,
                     height=14).pack(anchor="w")
        s = self.acq.s                                   # il caso corrente, ben visibile
        case_box = ctk.CTkFrame(head, fg_color=theme.PANEL, border_width=1, border_color=theme.ACCENT,
                                corner_radius=4)
        case_box.pack(fill="x", pady=(6, 8))
        ctk.CTkLabel(case_box, text=tr("CASO CORRENTE"), anchor="w", font=f.caption, text_color=theme.ACCENT,
                     height=14).pack(anchor="w", padx=12, pady=(8, 0))
        ctk.CTkLabel(case_box, text=s.case_number or "—", anchor="w", font=f.page, justify="left",
                     wraplength=WIDTH - 70).pack(anchor="w", padx=12)
        if getattr(s, "case_title", ""):
            ctk.CTkLabel(case_box, text=s.case_title, anchor="w", font=f.body, text_color=theme.TEXT_SOFT,
                         justify="left", wraplength=WIDTH - 70).pack(anchor="w", padx=12)
        where = " · ".join(x for x in (getattr(s, "place", ""), s.operator_name) if x)
        ctk.CTkLabel(case_box, text=where, anchor="w", font=f.small, text_color=theme.TEXT_DIM,
                     justify="left", wraplength=WIDTH - 70).pack(anchor="w", padx=12, pady=(0, 8))
        row = ctk.CTkFrame(head, fg_color="transparent")
        row.pack(fill="x")
        ctk.CTkLabel(row, text=tr("Acquisizione"), anchor="w", font=f.page).pack(side="left")
        self.state_label = ctk.CTkLabel(row, text=tr("avvio…"), font=f.bold, text_color=theme.TEXT_SOFT)
        self.state_label.pack(side="right")
        self.state_dot = ctk.CTkLabel(row, text="●", font=(theme.mono_font(), 12), text_color=theme.WARN)
        self.state_dot.pack(side="right", padx=(0, 6))
        self.case_label = ctk.CTkLabel(head, text="", anchor="w", font=f.small, text_color=theme.TEXT_DIM)
        self.case_label.pack(anchor="w")

        stats = ctk.CTkFrame(self, fg_color="transparent")
        stats.grid(row=1, column=0, sticky="ew", padx=12, pady=(10, 0))
        self.c_evidence = StatCard(stats, tr("Prove fissate"), f)
        self.c_requests = StatCard(stats, tr("Richieste HTTP"), f)
        self.c_time = StatCard(stats, tr("Durata"), f)
        self.c_evidence.value.configure(text_color=theme.OK)
        for i, c in enumerate((self.c_evidence, self.c_requests, self.c_time)):
            c.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else theme.GAP, 0))
            stats.grid_columnconfigure(i, weight=1, uniform="s")

        nav = Card(self, tr("Indirizzo"), f)
        nav.grid(row=2, column=0, sticky="ew", padx=12, pady=(theme.GAP, 0))
        nav.body.grid_columnconfigure(0, weight=1)
        self.url = ctk.CTkEntry(nav.body, placeholder_text="https://…", height=30, font=f.mono)
        self.url.grid(row=0, column=0, sticky="ew")
        self.url.bind("<Return>", lambda _e: self._go())
        self.btn_go = button(nav.body, tr("Apri"), self._go, primary=True, width=70)
        self.btn_go.grid(row=0, column=1, padx=(theme.GAP, 0))

        act = Card(self, tr("Fissa una prova"), f)
        act.grid(row=3, column=0, sticky="ew", padx=12, pady=(theme.GAP, 0))
        for i in range(2):
            act.body.grid_columnconfigure(i, weight=1, uniform="a")
        s = self.acq.s
        self.actions = []
        specs = [
            (tr("▣  Istantanea visibile"), lambda: self.acq.screenshot(False), s.shot_visible),
            (tr("▤  Istantanea pagina intera"), self._full_page, s.shot_full_page),
            (tr("‹›  Sorgente della pagina"), self.acq.save_html, s.save_html),
            (tr("✎  Annotazione"), None, True),
        ]
        for i, (text, fn, enabled) in enumerate(specs):
            cmd = self._note if fn is None else fn if fn == self._full_page else (lambda fn=fn: self.app.run_bg(fn))
            b = button(act.body, text, cmd, height=34)
            b.grid(row=i // 2, column=i % 2, sticky="ew", padx=(0 if i % 2 == 0 else theme.GAP, 0),
                   pady=(0 if i < 2 else theme.GAP, 0))
            if not enabled:
                b.configure(state="disabled")
            else:
                self.actions.append(b)
        self.note_entry = ctk.CTkEntry(act.body, placeholder_text=tr("testo dell'annotazione, poi Invio"), height=30,
                                       font=f.body)
        self.note_entry.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(theme.GAP, 0))
        self.note_entry.bind("<Return>", lambda _e: self._note())
        self.btn_video = button(act.body, tr(VIDEO_LABEL), self._video, height=34)
        self.btn_video.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(theme.GAP, 0))
        self.actions.append(self.btn_video)
        self.video_notice = ctk.CTkLabel(
            act.body, text=tr(VIDEO_NOTICE), justify="left", anchor="w", wraplength=WIDTH - 70, font=f.small,
            text_color=theme.WARN, fg_color=theme.INPUT, corner_radius=6)
        self._video_shown = False
        self._video_since = 0.0
        self._video_result_until = 0.0
        # avviso in rosso mentre si acquisisce la pagina intera (compare al clic, sparisce a fine acquisizione)
        self.full_notice = ctk.CTkLabel(
            act.body, text=tr(FULL_PAGE_NOTICE), justify="left", anchor="w", wraplength=WIDTH - 70, font=f.small,
            text_color=theme.ERR, fg_color=theme.INPUT, corner_radius=6)
        self._notice_since = 0.0

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=4, column=0, sticky="ew", padx=12, pady=(theme.GAP, 0))
        self.btn_stop = button(bar, tr("■  Chiudi e sigilla la sessione"), self._stop, danger=True, height=36)
        self.btn_stop.pack(side="left", fill="x", expand=True)
        self.btn_folder = button(bar, tr("Apri cartella"), lambda: self.app.open_dir(self.acq.case_dir), height=36)
        self.btn_folder.pack(side="left", padx=(theme.GAP, 0))
        self.btn_report = button(bar, tr("⎙  Report PDF"), self.app.make_report, height=36)   # compare a sessione sigillata

        log = Card(self, tr("Registro di audit"), f)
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
        ctk.CTkSwitch(log.body, text=tr("Sempre in primo piano"), variable=self.top_var, font=f.small,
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

    def _full_page(self) -> None:
        self.full_notice.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(theme.GAP, 0), ipadx=8, ipady=6)
        self._notice_since = time.time()
        self.acq.capturing = True              # lo rimette a False l'acquisizione, anche in caso di errore
        def job():
            try:
                self.acq.screenshot(True)
            finally:
                self.acq.capturing = False
        self.app.run_bg(job)

    def _video(self) -> None:
        if self.acq.video_active:
            self.acq.video_stop()
            self.btn_video.configure(state="disabled")
            return
        self._video_result_until = 0.0
        self.video_notice.configure(text=tr(VIDEO_NOTICE), fg_color=theme.INPUT, text_color=theme.WARN,
                                    font=self.fonts.small)
        self.video_notice.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(theme.GAP, 0), ipadx=8, ipady=6)
        self._video_shown = True
        self._video_since = time.time()
        self.btn_video.configure(text=tr(VIDEO_STOP_LABEL))
        self.app.run_bg(self.acq.video_start)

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
        elif self.acq.stopping:                # sigillo in corso: la finestra resta finche' non e' finito
            self.write(time.strftime("%H:%M:%S") + "  " + tr("Chiusura e sigillo in corso: attendi la fine, poi "
                                                              "potrai chiudere questa finestra."), "warn")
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
            self.state_label.configure(text=tr("in corso"), text_color=theme.TEXT)
            self.case_label.configure(text=self.acq.case_dir)
            self._enable(True)
        elif state == "stopping":
            self.state_dot.configure(text_color=theme.WARN)
            self.state_label.configure(text=tr("chiusura…"), text_color=theme.TEXT_SOFT)
            self._enable(False)
        else:
            self._done = True
            self.state_dot.configure(text_color=theme.TEXT_FAINT)
            self.state_label.configure(text=tr("sigillata") if state == "stopped" else tr("non avviata"),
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
        if self._video_shown and not self.acq.video_active and time.time() - self._video_since > 2:
            self._video_shown = False          # acquisizione video finita (o non partita): il pulsante torna com'era
            self.btn_video.configure(text=tr(VIDEO_LABEL), state="normal" if self.acq.running and not self.acq.stopping
                                     else "disabled")
            job = self.acq.video
            level, text = (job.result if job and job.result else ("err", tr("VIDEO NON ACQUISITO: vedi il registro")))
            bg, fg = {"ok": ("#1e8e3e", "#ffffff"), "warn": ("#f9c513", "#000000")}.get(level, ("#c62828", "#ffffff"))
            self.video_notice.configure(text=("✔  " if level != "err" else "✖  ") + text, fg_color=bg, text_color=fg,
                                        font=self.fonts.bold)
            self._video_result_until = time.time() + 20      # l'esito resta in vista 20 secondi
        job = self.acq.video
        if self._video_shown and job and not job.done.is_set():   # durante la scelta del video, istruzioni dedicate
            want = tr(PICK_NOTICE) if job.status == "scelta" else tr(VIDEO_NOTICE)
            if self.video_notice.cget("text") != want:
                self.video_notice.configure(text=want)
        if self._video_result_until and time.time() > self._video_result_until and not self._video_shown:
            self._video_result_until = 0.0
            self.video_notice.grid_forget()
            self.video_notice.configure(text=tr(VIDEO_NOTICE), fg_color=theme.INPUT, text_color=theme.WARN,
                                        font=self.fonts.small)
        if self._notice_since and not self.acq.capturing and time.time() - self._notice_since > 8:
            self.full_notice.grid_forget()
            self._notice_since = 0.0
        self.after(500, self._tick)
