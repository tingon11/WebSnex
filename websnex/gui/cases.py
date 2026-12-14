# WebSnex — gestore dei casi.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Gestore dei casi e consultazione in sola lettura.

CaseManager   elenco dei casi (aperti / sigillati): nuovo caso, continua un caso aperto, sigilla, verifica
CaseViewer    il caso aperto in consultazione: sessioni, contenuto di ogni sessione, anteprima di testi,
              immagini e video. Nessuna scrittura nella cartella del caso: i file si leggono soltanto e,
              per aprirli con un altro programma, se ne fa una copia in work/consultazione.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog

import customtkinter as ctk

from .. import cases, custody, firefox, report, tools
from ..acquisition import _safe
from ..paths import DEFAULT_CASES_DIR, WORK_DIR
from ..settings import SESSION_FIELDS, Settings
from . import frameless, theme
from .widgets import Card, Table, button, confirm
from ..i18n import tr

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"}
TEXT_EXT = {".html", ".htm", ".txt", ".json", ".jsonl", ".log", ".csv", ".xml", ".sha256", ".keys", ".md", ".css",
            ".js", ".vtt", ".srt", ".har"}
VIDEO_EXT = {".mp4", ".webm", ".mkv", ".mov", ".ogg", ".ogv", ".m4v", ".m4a", ".mp3", ".wav", ".avi", ".ts"}
MAX_TEXT = 1_500_000            # byte di testo mostrati in anteprima
MAX_LINE = 4_000                # caratteri per riga in anteprima: Tk si blocca su righe di molti MB
MAX_TEXT_LONG = 300_000         # byte letti dai file a righe lunghe (HAR, JSONL con contenuti)
MAX_IMAGE_HEIGHT = 7000         # pixel (dopo la riduzione alla larghezza dell'anteprima)
FILTERS = ("Tutti", "Aperti", "Sigillati", "Archivio")


def _local(t: str) -> str:
    t = str(t or "")
    return (t[:10] + " " + t[11:19]) if len(t) >= 19 else t


def _size(n) -> str:
    try:
        n = int(n)
    except (TypeError, ValueError):
        return ""
    for unit in ("byte", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:,} {unit}".replace(",", ".") if unit == "byte" else f"{n:.1f} {unit}".replace(".", ",")
        n /= 1024
    return ""


def _open_external(path: str) -> None:
    if sys.platform == "win32":
        os.startfile(path)  # noqa: S606
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", path])


WS_MISSING = "Scarica Wireshark per utilizzare questa funzione"


class _Tooltip:
    """Suggerimento al passaggio del mouse; vuoto = nessun suggerimento. Funziona anche sui pulsanti disattivati."""

    def __init__(self, widget, font) -> None:
        self.widget, self.font, self.text, self.win = widget, font, "", None
        widget.bind("<Enter>", self._show, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def _show(self, _e=None) -> None:
        if not self.text or self.win:
            return
        self.win = tk.Toplevel(self.widget)
        self.win.wm_overrideredirect(True)
        self.win.attributes("-topmost", True)
        x = self.widget.winfo_rootx() + 8
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        self.win.geometry(f"+{x}+{y}")
        ctk.CTkLabel(self.win, text=self.text, font=self.font, fg_color=theme.NEUTRAL, text_color=theme.TEXT,
                     corner_radius=4, padx=8, pady=4).pack()

    def _hide(self, _e=None) -> None:
        if self.win:
            self.win.destroy()
            self.win = None


def _center(win, root, w: int, h: int) -> None:
    try:
        x = root.winfo_rootx() + (root.winfo_width() - w) // 2
        y = root.winfo_rooty() + (root.winfo_height() - h) // 3
    except tk.TclError:
        x, y = 80, 60
    win.geometry(f"{w}x{h}+{max(x, 0)}+{max(y, 0)}")


OK_BG, BAD_BG = "#15803d", "#b91c1c"          # esito di un controllo: scritta bianca su verde o su rosso


def paint_verdict(label: ctk.CTkLabel, ok: bool | None, text: str = "") -> None:
    """Esito ben visibile: sfondo verde e scritta bianca se è tutto a posto, sfondo rosso se ci sono problemi.
    ok None = nessun esito (l'etichetta sparisce)."""
    if ok is None:
        label.grid_remove()
        return
    label.configure(text=("  ✓  " if ok else "  ✗  ") + text + "  ", fg_color=OK_BG if ok else BAD_BG,
                    text_color="#ffffff")
    label.grid()


def info_window(root, fonts, title: str, lines: list[str], ok: bool | None = None) -> None:
    """Finestra con un testo da leggere (esito di una verifica)."""
    win = ctk.CTkToplevel(root)
    win.title(title)
    win.transient(root)
    _center(win, root, 640, 420)
    box = ctk.CTkFrame(win, fg_color=theme.PANEL, border_width=1, border_color=theme.BORDER, corner_radius=4)
    box.pack(fill="both", expand=True, padx=10, pady=10)
    color = theme.TEXT_DIM if ok is None else (theme.OK if ok else theme.ERR)
    ctk.CTkLabel(box, text=title.upper(), font=fonts.title, text_color=color, anchor="w").pack(
        fill="x", padx=18, pady=(16, 6))
    text = ctk.CTkTextbox(box, font=fonts.mono, wrap="word", fg_color=theme.INPUT)
    text.pack(fill="both", expand=True, padx=18, pady=(0, 10))
    text.insert("1.0", "\n".join(lines))
    text.configure(state="disabled")
    button(box, tr("Chiudi"), win.destroy).pack(anchor="e", padx=18, pady=(0, 14))
    win.after(60, lambda: frameless.style_titlebar(win, theme.BG, theme.TEXT_SOFT, theme.BORDER))
    win.after(80, lambda: (win.lift(), win.focus_force()) if win.winfo_exists() else None)


# ====================================================================== gestore
class CaseManager(ctk.CTkFrame):
    """Scheda "Casi" della finestra principale."""

    COLUMNS = (("state", "Stato", 110, False, "w"), ("number", "Numero", 170, False, "w"),
               ("title", "Oggetto", 260, True, "w"), ("operator", "Operatore", 160, False, "w"),
               ("sessions", "Sessioni", 80, False, "center"), ("last", "Ultima attività", 150, False, "w"))

    def __init__(self, parent, app) -> None:
        super().__init__(parent, fg_color="transparent", corner_radius=0)
        self.app = app
        self.fonts = app.fonts
        self.items: list[cases.CaseInfo] = []
        self.shown: list[cases.CaseInfo] = []
        self.busy = False
        theme.style_tables(app)
        self._build()
        self.refresh()

    @property
    def base(self) -> str:
        return os.path.normpath(self.app._cases_dir() or DEFAULT_CASES_DIR)

    def _build(self) -> None:
        f = self.fonts
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        head = ctk.CTkFrame(self, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", padx=2, pady=(0, 0))
        head.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(head, text=tr("Apri un caso per continuare il lavoro, creane uno nuovo o consulta in sola lettura "
                                "un caso sigillato."), anchor="w", font=f.small, text_color=theme.TEXT_SOFT).grid(
            row=1, column=0, sticky="w")
        self.where = ctk.CTkLabel(head, text="", anchor="w", font=f.small, text_color=theme.TEXT_DIM)
        self.where.grid(row=2, column=0, sticky="w")
        self.filter = tk.StringVar(value=tr(FILTERS[0]))
        ctk.CTkSegmentedButton(head, variable=self.filter, values=[tr(x) for x in FILTERS], height=30, font=f.body,
                               fg_color=theme.INPUT, selected_color=theme.ACCENT_DIM,
                               selected_hover_color=theme.BTN_HOVER, unselected_color=theme.INPUT,
                               unselected_hover_color=theme.HOVER, text_color=theme.TEXT, corner_radius=4,
                               command=lambda _v: self._fill()).grid(row=1, column=1, rowspan=2, padx=(0, 8))
        button(head, tr("Aggiorna"), self.refresh, width=100).grid(row=1, column=2, rowspan=2)

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew", pady=(8, 0))
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(0, weight=1)
        self.table = Table(body, self.COLUMNS, tags={"aperto": theme.OK, "sigillato": theme.TEXT_SOFT})
        self.table.grid(row=0, column=0, sticky="nsew")
        self.table.tree.bind("<<TreeviewSelect>>", lambda _e: self._selected())
        self.table.tree.bind("<Double-1>", lambda _e: self._view())
        det = Card(body, tr("Dettagli del caso"), f)
        det.grid(row=0, column=1, sticky="nsew", padx=(theme.GAP, 0))
        det.configure(width=360)
        det.grid_propagate(False)
        det.body.grid_columnconfigure(0, weight=1)
        det.body.grid_rowconfigure(0, weight=1)
        self.details = ctk.CTkTextbox(det.body, font=f.small, wrap="word", fg_color=theme.INPUT, width=330)
        self.details.grid(row=0, column=0, sticky="nsew")
        self.details.configure(state="disabled")

        # tre righe di comandi: lavoro sul caso, verifiche, chiusura (entrano anche nella finestra più stretta)
        bars = ctk.CTkFrame(self, fg_color="transparent")
        bars.grid(row=2, column=0, rowspan=2, sticky="ew", pady=(theme.GAP, 4))
        bar = ctk.CTkFrame(bars, fg_color="transparent")
        bar.pack(fill="x")
        self.btn_new = button(bar, tr("＋  Nuovo caso"), self._new, primary=True, width=140)
        self.btn_new.pack(side="left")
        self.btn_continue = button(bar, tr("▶  Apri e continua il caso"), self._continue, width=190)
        self.btn_continue.pack(side="left", padx=(theme.GAP, 0))
        self.btn_view = button(bar, tr("◉  Consulta (sola lettura)"), self._view, width=200)
        self.btn_view.pack(side="left", padx=(theme.GAP, 0))
        self.btn_folder = button(bar, tr("Apri cartella"), self._folder, width=120)
        self.btn_folder.pack(side="left", padx=(theme.GAP, 0))
        bar_check = ctk.CTkFrame(bars, fg_color="transparent")
        bar_check.pack(fill="x", pady=(4, 0))
        self.btn_logs = button(bar_check, tr("⛓  Controlla i registri del caso"), self._check_logs, width=240)
        self.btn_logs.pack(side="left")
        self.btn_verify = button(bar_check, tr("Verifica il sigillo"), self._verify, width=150)
        self.btn_verify.pack(side="left", padx=(theme.GAP, 0))
        self.btn_tsa = button(bar_check, tr("⏱  Marca temporale mancante"), self._late_timestamp, width=230)
        self.btn_tsa.pack(side="left", padx=(theme.GAP, 0))
        self.btn_received = button(bar_check, tr("🛡  Verifica un caso ricevuto…"), self._verify_received, width=220)
        self.btn_received.pack(side="left", padx=(theme.GAP, 0))
        bar2 = ctk.CTkFrame(bars, fg_color="transparent")
        bar2.pack(fill="x", pady=(4, 0))
        self.btn_seal = button(bar2, tr("⛓  Chiudi e sigilla il caso…"), self._seal, danger=True, width=220)
        self.btn_seal.pack(side="right")
        self.btn_delete = button(bar2, tr("✕  Elimina il caso…"), self._delete, danger=True, width=170)
        self.btn_delete.pack(side="right", padx=(0, theme.GAP))
        self.btn_archive = button(bar2, tr("▣  Archivia (zip + hash)…"), self._archive, width=200)
        self.btn_archive.pack(side="left")
        self.btn_export = button(bar2, tr("⇪  Esporta (zip + hash)…"), self._export, width=200)
        self.btn_export.pack(side="left", padx=(theme.GAP, 0))
        self.verdict = ctk.CTkLabel(self, text="", anchor="w", font=f.bold, corner_radius=4, height=34,
                                    cursor="hand2")
        self.verdict.grid(row=4, column=0, sticky="ew", padx=2, pady=(2, 6))
        self.verdict.grid_remove()                   # compare con l'esito di «Controlla i registri del caso»
        self.verdict.bind("<Button-1>", lambda _e: self._verdict_details())
        self._verdict = None                         # (cartella del caso, titolo, righe, esito)
        self.status = ctk.CTkLabel(self, text="", anchor="w", font=f.small, text_color=theme.TEXT_SOFT)
        self.status.grid(row=5, column=0, sticky="ew", padx=4, pady=(0, 4))
        self.progress = ctk.CTkProgressBar(self, height=4, mode="indeterminate")

    # ------------------------------------------------------------------ elenco
    def refresh(self) -> None:
        self.where.configure(text=tr("Cartella dei casi: {base}", base=self.base))
        self.items = cases.list_cases(self.base)
        self.archived = cases.list_archive(self.base)
        self._fill()

    @property
    def archive_mode(self) -> bool:
        return self.filter.get() == tr("Archivio")

    def _fill(self) -> None:
        tree = self.table.tree
        if self.archive_mode:
            keep = (self.current_card or {}).get("dir", "")
            tree.delete(*tree.get_children())
            self.shown = []
            for i, a in enumerate(self.archived):
                k = a.get("case") or {}
                tree.insert("", "end", iid=str(i), tags=("sigillato",), values=(
                    tr("▣ ARCHIVIATO"), a.get("case_number", ""), k.get("case_title", ""), k.get("operator_name", ""),
                    len(a.get("sessions", [])), _local(a.get("archived_local", ""))))
                if a.get("dir") == keep:
                    tree.selection_set(str(i))
            self.status.configure(text=tr("{n_archived} casi archiviati in {x}", n_archived=len(self.archived), x=os.path.join(self.base, cases.ARCHIVE_DIR)), text_color=theme.TEXT_SOFT)
            self._selected()
            return
        keep = self.current.root if self.current else ""
        tree.delete(*tree.get_children())
        want = self.filter.get()
        self.shown = [c for c in self.items if want == tr("Tutti") or (want == tr("Aperti")) != c.sealed]
        current_root = self._current_case_root()
        for i, c in enumerate(self.shown):
            state = tr("■ SIGILLATO") if c.sealed else (tr("● IN CORSO") if c.root == current_root else tr("● APERTO"))
            tree.insert("", "end", iid=str(i), tags=(c.status,), values=(
                state, c.number, c.case.get("case_title", ""), c.case.get("operator_name", ""), len(c.sessions),
                _local(c.last_local)))
            if c.root == keep:
                tree.selection_set(str(i))
        n_open = sum(1 for c in self.items if not c.sealed)
        self.status.configure(text=tr("{n_items} casi · {n_open} aperti · {x} sigillati · {n_archived} in archivio", n_items=len(self.items), n_open=n_open, x=len(self.items) - n_open, n_archived=len(self.archived)),
                              text_color=theme.TEXT_SOFT)
        self._selected()

    @property
    def current(self) -> cases.CaseInfo | None:
        sel = self.table.tree.selection() if hasattr(self, "table") else ()
        if not sel or self.archive_mode:
            return None
        try:
            return self.shown[int(sel[0])]
        except (ValueError, IndexError):
            return None

    @property
    def current_card(self) -> dict | None:
        sel = self.table.tree.selection() if hasattr(self, "table") else ()
        if not sel or not self.archive_mode:
            return None
        try:
            return self.archived[int(sel[0])]
        except (ValueError, IndexError, AttributeError):
            return None

    def _current_case_root(self) -> str:
        """Il caso con una sessione di acquisizione in corso (se c'e')."""
        acq = self.app.acq
        if acq and acq.case_root and (acq.running or (acq.custody and not acq.custody.closed)):
            return os.path.normpath(acq.case_root)
        return ""

    def _selected(self) -> None:
        c = self.current
        busy_case = self._current_case_root()
        for b in (self.btn_continue, self.btn_view, self.btn_folder, self.btn_seal, self.btn_verify, self.btn_delete,
                  self.btn_archive, self.btn_export, self.btn_tsa, self.btn_logs):
            b.configure(state="disabled")
        if self._verdict and (not c or self.current_card or c.root != self._verdict[0]):
            self._verdict = None                     # l'esito vale per il caso su cui è stato chiesto
            paint_verdict(self.verdict, None)
        self.btn_new.configure(state="disabled" if self.busy else "normal")
        self.btn_received.configure(state="disabled" if self.busy else "normal")
        self.btn_verify.configure(text=tr("Verifica lo zip") if self.archive_mode else tr("Verifica il sigillo"))
        card = self.current_card
        if card:
            self._card_details(card)
            if not self.busy:
                for b in (self.btn_view, self.btn_folder, self.btn_verify, self.btn_export):
                    b.configure(state="normal")
            return
        self._details(c)
        if not c or self.busy:
            return
        self.btn_view.configure(state="normal")
        self.btn_folder.configure(state="normal")
        if os.path.isfile(os.path.join(c.root, cases.AUDIT_FILE)):
            self.btn_logs.configure(state="normal")
        if c.sealed:
            for b in (self.btn_verify, self.btn_archive, self.btn_export):
                b.configure(state="normal")
        else:
            self.btn_continue.configure(state="normal")
            if os.path.normpath(c.root) != busy_case:
                self.btn_seal.configure(state="normal")
                self.btn_delete.configure(state="normal")
                if c.active_sessions:
                    self.btn_tsa.configure(state="normal")

    def _card_details(self, a: dict) -> None:
        k = a.get("case") or {}
        lines = [tr("Caso {case_number}", case_number=a.get('case_number', '')), k.get("case_title", ""), "",
                 tr("ARCHIVIATO il {x} da {archived_by}", x=_local(a.get('archived_local', '')), archived_by=a.get('archived_by', '')),
                 tr("Sigillato il {x} da {sealed_by}", x=_local(a.get('sealed_local', '')), sealed_by=a.get('sealed_by', ''))]
        for key, label in (("authority", tr("Disposto da")), ("assignment", tr("Incarico")), ("party", tr("Parti")),
                           ("operator_name", tr("Operatore")), ("agency", tr("Ente / studio")), ("place", tr("Luogo")),
                           ("case_notes", tr("Note"))):
            if k.get(key):
                lines.append(f"{label}: {k.get(key)}")
        lines += ["", tr("Sessioni: {n_sessions}", n_sessions=len(a.get('sessions', [])))]
        lines += [tr("  · {session}  {evidence} prove", session=x.get('session'), evidence=x.get('evidence', 0)) for x in a.get("sessions", [])]
        lines += ["", tr("Archivio: {zip} ({x}, {files} file)", zip=a.get('zip'), x=_size(a.get('zip_size')), files=a.get('files')),
                  tr("SHA-256 dello zip: {zip_sha256}", zip_sha256=a.get('zip_sha256')), tr("SHA-256 di seal.json: {seal_sha256}", seal_sha256=a.get('seal_sha256'))]
        lines += [tr("Report: {file}", file=r.get('file')) for r in a.get("reports", [])]
        lines += ["", a.get("dir", "")]
        self.details.configure(state="normal")
        self.details.delete("1.0", "end")
        self.details.insert("1.0", "\n".join(lines))
        self.details.configure(state="disabled")

    def _details(self, c: cases.CaseInfo | None) -> None:
        lines = []
        if c:
            k = c.case
            lines += [tr("Caso {number}", number=c.number), k.get("case_title", ""), ""]
            lines.append(tr("Stato: ") + (tr("SIGILLATO il ") + _local(c.seal.get("sealed_local", "")) if c.sealed
                                      else tr("aperto")))
            if c.sealed:
                lines.append(tr("Sigillato da: {operator}", operator=c.seal.get('operator', '')))
                lines.append(tr("File sotto sigillo: {n_files}", n_files=len(c.seal.get('files', []))))
            for key, label in (("authority", tr("Disposto da")), ("assignment", tr("Incarico")), ("party", tr("Parti")),
                               ("operator_name", tr("Operatore")), ("agency", tr("Ente / studio")), ("place", tr("Luogo")),
                               ("case_notes", tr("Note"))):
                if k.get(key):
                    lines.append(f"{label}: {k.get(key)}")
            lines += ["", tr("Aperto: {x}", x=_local(c.created_local)), tr("Ultima attività: {x}", x=_local(c.last_local)),
                      tr("Sessioni: {n_active_sessions}", n_active_sessions=len(c.active_sessions)) + (tr(" (+{x} eliminate)", x=len(c.sessions) - len(c.active_sessions)) if len(c.sessions) != len(c.active_sessions)
                                                               else "")]
            for s in c.sessions:
                state = "  (ELIMINATA)" if s.deleted else ("" if s.closed else tr("  (non chiusa)"))
                lines.append(tr("  · {sid}  {n_evidence} prove{state}", sid=s.sid, n_evidence=len(s.evidence), state=state))
            lines += ["", c.root]
        self.details.configure(state="normal")
        self.details.delete("1.0", "end")
        self.details.insert("1.0", "\n".join(lines) if lines else tr("Seleziona un caso."))
        self.details.configure(state="disabled")

    def say(self, text: str, kind: str = "") -> None:
        color = {"err": theme.ERR, "warn": theme.WARN, "ok": theme.OK}.get(kind, theme.TEXT_SOFT)
        if self.winfo_exists():
            self.status.configure(text=text, text_color=color)

    def _set_busy(self, on: bool) -> None:
        self.busy = on
        if on:
            self.progress.grid(row=6, column=0, sticky="ew", padx=4, pady=(0, 6))   # sotto il testo, non sopra
            self.progress.start()
        else:
            self.progress.stop()
            self.progress.grid_remove()
        self._selected()

    # ------------------------------------------------------------------ azioni
    def _folder(self) -> None:
        if self.current_card:
            self.app.open_dir(self.current_card["dir"])
        elif self.current:
            self.app.open_dir(self.current.root)

    def _operator(self) -> str:
        self.app._collect()
        return self.app.settings.operator_name

    def _job(self, start: str, work, done_ok) -> None:
        """Operazione lenta in un thread, con barra di avanzamento; done_ok(risultato) sul thread dell'interfaccia."""
        self._set_busy(True)
        self.say(start, "warn")

        def run():
            try:
                res, err = work(lambda t: self.app.ui(lambda: self.say(t, "warn"))), None
            except Exception as e:  # noqa: BLE001
                res, err = None, e

            def done():
                self._set_busy(False)
                if err is not None:
                    self.say(tr("Operazione non riuscita: {err}", err=err), "err")
                    self.app.say(tr("Operazione non riuscita: {err}", err=err), "err")
                else:
                    done_ok(res)
            self.app.ui(done)
        threading.Thread(target=run, daemon=True).start()

    def _view(self) -> None:
        card = self.current_card
        if card:
            self._job(tr("Apro l'archivio in sola lettura…"),
                      lambda p: cases.open_archive(card, WORK_DIR, p),
                      lambda root: (self.say(tr("Archivio aperto in sola lettura (copia estratta dallo zip verificato)."),
                                             "ok"),
                                    CaseViewer(self.app, root, origin=tr("archivio {zip} · sha256 {zip_sha256}", zip=card.get('zip'), zip_sha256=card.get('zip_sha256')))))
            return
        c = self.current
        if c:
            CaseViewer(self.app, c.root)

    def _delete(self) -> None:
        c = self.current
        if not c or c.sealed or self.busy:
            return
        if os.path.normpath(c.root) == self._current_case_root():
            self.say(tr("C'è una sessione in corso su questo caso: chiudila prima."), "err")
            return
        text = (tr("Il caso {number} verrà eliminato definitivamente dal disco, con tutte le sue {n_sessions} "
                   "sessioni e i file acquisiti:\n{root}\n\nL'operazione non si può annullare. Nel registro dei "
                   "casi ({REGISTRY_FILE}) resta annotato che cosa è stato eliminato, quando e da chi.", number=c.number, n_sessions=len(c.sessions), root=c.root, REGISTRY_FILE=cases.REGISTRY_FILE))

        def go():
            op = self._operator()
            self._job(tr("Elimino il caso {number}…", number=c.number), lambda _p: cases.delete_case(c.root, op),
                      lambda _r: (self.refresh(), self.say(tr("Caso {number} eliminato.", number=c.number), "ok")))
        confirm(self.app, tr("Elimina il caso"), text, tr("Elimina definitivamente"), go, self.fonts)

    def can_delete_session(self, case_root: str) -> str:
        """Perché non si può eliminare una sessione di questo caso ("" = si può)."""
        if self.busy:
            return tr("un'altra operazione è in corso")
        if os.path.normpath(case_root) == self._current_case_root():
            return tr("c'è una sessione in corso su questo caso: chiudila prima")
        return ""

    def do_delete_session(self, c: cases.CaseInfo, sid: str, reason: str, after=None) -> None:
        op = self._operator()

        def finished(e):
            msg = tr("Sessione {sid} eliminata: annotata nel registro di audit (riga #{seq}), catena di hash integra.", sid=sid, seq=e.get('seq'))
            self.refresh()
            self.say(msg, "ok")
            if after:
                after(msg)
        self._job(tr("Elimino la sessione {sid}…", sid=sid), lambda _p: cases.delete_session(c.root, sid, op, reason), finished)

    def _late_timestamp(self) -> None:
        """Marca temporale RFC 3161 per le sessioni chiuse che non l'hanno avuta (TSA giù alla chiusura)."""
        c = self.current
        if not c or c.sealed or self.busy:
            return
        if os.path.normpath(c.root) == self._current_case_root():
            self.say(tr("C'è una sessione in corso su questo caso: chiudila prima."), "err")
            return
        self.app._collect()
        s = Settings(**self.app.settings.as_dict())
        if not s.operator_name:
            s.operator_name = self._operator()

        def work(progress):
            done, failed = [], []
            todo = cases.missing_timestamps(c.root)
            for sid in todo:
                try:
                    cases.timestamp_session(c.root, sid, s, progress)
                    done.append(sid)
                except Exception as e:  # noqa: BLE001
                    failed.append(f"{sid}: {e}")
            return todo, done, failed

        def finished(res):
            todo, done, failed = res
            self.refresh()
            if not todo:
                self.say(tr("Caso {number}: tutte le sessioni chiuse hanno già una marca temporale valida.", number=c.number), "ok")
                return
            lines = [tr("Sessioni senza marca temporale: {n_todo}", n_todo=len(todo)), ""] + \
                [tr("marcata ora: {sid}", sid=sid) for sid in done] + [tr("NON marcata: {x}", x=x) for x in failed] + \
                ["", tr("La marca posticipata porta l'ora reale della TSA (successiva alla chiusura della sessione) ed è "
                     "annotata in coda al registro di audit: il manifest e le righe già scritte non cambiano.")]
            self.say(tr("Marche temporali: {n_done} ottenute, {n_failed} non riuscite.", n_done=len(done), n_failed=len(failed)),
                     "ok" if not failed else "err")
            info_window(self.app, self.fonts, tr("Caso {number} · marche temporali", number=c.number), lines, not failed)
        self._job(tr("Chiedo le marche temporali mancanti del caso {number}…", number=c.number), work, finished)

    def _archive(self) -> None:
        c = self.current
        if not c or not c.sealed or self.busy:
            return
        text = (tr("Il caso {number} viene verificato (sigillo e impronte), compresso in uno zip, riletto "
                   "file per file contro seal.json e spostato nell'archivio dei casi ({x}) con la sua "
                   "impronta SHA-256 e una scheda con le informazioni di base. Poi la cartella del caso viene "
                   "tolta dall'elenco: resta consultabile ed esportabile dal filtro «Archivio».", number=c.number, x=os.path.join(self.base, cases.ARCHIVE_DIR)))

        def go():
            op = self._operator()
            self._job(tr("Archivio il caso {number}…", number=c.number), lambda p: cases.archive_case(c.root, op, p),
                      lambda card: (self.refresh(), self.say(tr("Caso {number} archiviato: {zip} sha256 {zip_sha256}", number=c.number, zip=card['zip'], zip_sha256=card['zip_sha256']), "ok")))
        confirm(self.app, tr("Archivia il caso"), text, tr("Archivia"), go, self.fonts, danger=False)

    def _export(self) -> None:
        card, c = self.current_card, self.current
        if self.busy or not (card or (c and c.sealed)):
            return
        dest = filedialog.askdirectory(parent=self.app, title=tr("Cartella in cui esportare lo zip del caso"))
        if not dest:
            return
        op = self._operator()
        s = Settings(**self.app.settings.as_dict())
        if not firefox.find(s.firefox_path):
            self.say(tr("Firefox non trovato: serve per l'attestazione PDF dell'esportazione (scheda Componenti)."), "err")
            return
        self._job(tr("Esporto il caso…"),
                  lambda p: cases.export_case(self.base, op, os.path.normpath(dest), case_root=c.root if c else "",
                                              card=card, progress=p, settings=s),
                  lambda r: (self.say(tr("Esportato: {x}  sha256 {x2}  · attestazione PDF accanto", x=r[0], x2=r[1]), "ok"),
                             self.refresh(), self.app.open_dir(os.path.dirname(r[0]))))

    def _continue(self) -> None:
        c = self.current
        if not c or c.sealed:
            return
        if self.app.acq and self.app.acq.running:
            self.say(tr("C'è una sessione di acquisizione in corso: chiudila prima di cambiare caso."), "err")
            return
        meta = cases._read_json(os.path.join(c.root, cases.CASE_FILE))
        sett = meta.get("settings") or {}               # ultima sessione: luogo, presenti, indirizzo
        self.app.use_case(c.case, c.number, last={k: sett.get(k) or c.case.get(k, "") for k in SESSION_FIELDS})

    def _new(self) -> None:
        if self.app.acq and self.app.acq.running:
            self.say(tr("C'è una sessione di acquisizione in corso: chiudila prima di aprire un nuovo caso."), "err")
            return
        self.app.new_case()

    def create(self, s: Settings) -> str | None:
        """Crea il caso con i dati della scheda Caso corrente. Restituisce l'errore, o None se il caso e' stato creato."""
        if not s.case_number:
            return tr("Indica il numero del caso.")
        if not s.operator_name:
            return tr("Indica l'operatore.")
        try:
            root = cases.create_case(self.base, s, _safe)
        except (OSError, ValueError) as e:
            return str(e)
        self.refresh()
        for i, c in enumerate(self.shown):
            if os.path.normpath(c.root) == os.path.normpath(root):
                self.table.tree.selection_set(str(i))
        self.say(tr("Caso {case_number} creato in {root}. «Avvia nuova sessione nel browser» avvia la prima sessione.", case_number=s.case_number, root=root), "ok")
        return None

    def _seal(self) -> None:
        c = self.current
        if not c or c.sealed or self.busy:
            return
        if os.path.normpath(c.root) == self._current_case_root():
            self.say(tr("Chiudi e sigilla la sessione in corso prima di chiudere il caso."), "err")
            return
        self.app._collect()
        s = Settings(**self.app.settings.as_dict())
        if not firefox.find(s.firefox_path):
            self.say(tr("Firefox non trovato: serve per creare i report PDF (scheda Componenti)."), "err")
            return
        if not s.operator_name:
            self.say(tr("Indica l'operatore nella scheda Caso corrente: il sigillo porta il suo nome."), "err")
            return
        warn = ""
        if c.open_sessions:
            warn = (tr("\n\nAttenzione: {n_open_sessions} sessioni risultano non chiuse ({x}). Verranno segnalate "
                       "nei report e nel sigillo.", n_open_sessions=len(c.open_sessions), x=', '.join(c.open_sessions)))
        if not c.sessions:
            warn += tr("\n\nAttenzione: il caso non ha ancora sessioni di acquisizione.")
        text = (tr("Il caso {number} verrà chiuso definitivamente.\n\nWebSnex verifica il registro di audit e "
                   "le impronte di tutte le {n_sessions} sessioni, crea nella cartella reports del caso i "
                   "report PDF finali (uno del caso e uno per sessione), scrive seal.json con l'impronta di "
                   "ogni file e annota il sigillo nel registro di audit. Poi i file diventano di sola lettura "
                   "e il caso non accetta più sessioni.\n\nOperatore: {operator_name}{warn}", number=c.number, n_sessions=len(c.sessions), operator_name=s.operator_name, warn=warn))
        confirm(self.app, tr("Chiudi e sigilla il caso"), text, tr("Sigilla il caso"), lambda: self._do_seal(c, s), self.fonts)

    def _do_seal(self, c: cases.CaseInfo, s: Settings) -> None:
        self._set_busy(True)
        self.say(tr("Sigillo del caso {number}…", number=c.number), "warn")

        def run():
            try:
                seal = cases.seal_case(c.root, s, lambda t: self.app.ui(lambda: self.say(tr("Sigillo: ") + t, "warn")))
                msg, kind = (tr("Caso {number} sigillato: {n_files} file, seal.json sha256 {x}…  Report in {x2}", number=c.number, n_files=len(seal['files']), x=seal['seal_sha256'][:16], x2=os.path.join(c.root, 'reports'))), "ok"
            except Exception as e:  # noqa: BLE001
                msg, kind = tr("Sigillo non riuscito: {e}", e=e), "err"

            def done():
                if not self.winfo_exists():
                    self.app.say(msg, kind)
                    return
                self._set_busy(False)
                self.refresh()
                self.say(msg, kind)
                self.app.say(msg, kind)
            self.app.ui(done)
        threading.Thread(target=run, daemon=True).start()

    def _check_logs(self) -> None:
        """Tutti i registri del caso scelto: catena del registro di audit, manifest di ogni sessione, sigillo."""
        c = self.current
        if not c or self.busy:
            return
        self._verdict = None
        paint_verdict(self.verdict, None)

        def finished(res):
            ok, lines = res
            n = len(c.active_sessions)
            text = (tr("Caso {number}: registri integri ({n} sessioni controllate). Clicca per i dettagli.",
                       number=c.number, n=n) if ok else
                    tr("Caso {number}: PROBLEMI NEI REGISTRI. Clicca per i dettagli.", number=c.number))
            self._verdict = (c.root, tr("Caso {number} · controllo dei registri", number=c.number), lines, ok)
            paint_verdict(self.verdict, ok, text)
            self.say(tr("Controllo dei registri del caso {number} terminato.", number=c.number),
                     "ok" if ok else "err")
            if not ok:
                self._verdict_details()
        self._job(tr("Controllo i registri del caso {number}…", number=c.number),
                  lambda p: cases.check_logs(c.root, p), finished)

    def _verify_received(self) -> None:
        """Caso sigillato ricevuto da un altro operatore (zip esportato o cartella): verifica completa, senza rete."""
        if self.busy:
            return
        path = filedialog.askopenfilename(
            parent=self.app, title=tr("Zip del caso ricevuto (o seal.json nella cartella del caso)"),
            filetypes=[(tr("Caso WebSnex"), "*.zip seal.json"), (tr("Tutti i file"), "*.*")])
        if not path:
            return
        name = os.path.basename(path) if path.lower().endswith(".zip") else os.path.basename(os.path.dirname(path))
        self._verdict = None
        paint_verdict(self.verdict, None)

        def finished(res):
            ok, lines = res
            title = tr("Caso ricevuto {name} · verifica offline", name=name)
            text = (tr("Caso ricevuto {name}: sigillo INTEGRO, verificato senza rete. Clicca per i dettagli.", name=name)
                    if ok else tr("Caso ricevuto {name}: sigillo NON INTEGRO. Clicca per i dettagli.", name=name))
            self._verdict = (self.current.root if self.current else "", title, lines, ok)
            paint_verdict(self.verdict, ok, text)
            self.say(tr("Verifica del caso ricevuto terminata."), "ok" if ok else "err")
            info_window(self.app, self.fonts, title, lines, ok)
        self._job(tr("Verifico il caso ricevuto (senza rete)…"),
                  lambda p: cases.verify_received(path, WORK_DIR, p), finished)

    def _verdict_details(self) -> None:
        if self._verdict:
            _root, title, lines, ok = self._verdict
            info_window(self.app, self.fonts, title, lines, ok)

    def _verify(self) -> None:
        card = self.current_card
        if card and not self.busy:
            self._job(tr("Verifico l'archivio…"), lambda p: cases.verify_archive(card, p),
                      lambda r: (self.say((tr("Archivio integro: ") if r[0] else tr("ARCHIVIO NON INTEGRO: ")) + r[1][0],
                                          "ok" if r[0] else "err"),
                                 info_window(self.app, self.fonts, tr("Archivio {case_number} · ", case_number=card.get('case_number'))
                                             + ("integro" if r[0] else tr("NON integro")), r[1], r[0])))
            return
        c = self.current
        if not c or not c.sealed or self.busy:
            return
        self._set_busy(True)

        def run():
            try:
                ok, lines = cases.verify_seal(c.root, lambda t: self.app.ui(lambda: self.say(t)))
            except Exception as e:  # noqa: BLE001
                ok, lines = False, [tr("verifica non riuscita: {e}", e=e)]

            def done():
                if not self.winfo_exists():
                    return
                self._set_busy(False)
                self.say((tr("Sigillo integro: ") if ok else tr("SIGILLO NON INTEGRO: ")) + lines[0], "ok" if ok else "err")
                info_window(self.app, self.fonts, tr("Caso {number} · ", number=c.number) + (tr("sigillo integro") if ok else
                                                                       tr("sigillo NON integro")), lines, ok)
            self.app.ui(done)
        threading.Thread(target=run, daemon=True).start()


class DeleteSessionDialog(ctk.CTkToplevel):
    """Elimina la sessione che si sta guardando nella consultazione: motivo, poi la conferma."""

    def __init__(self, viewer: "CaseViewer", s: cases.SessionInfo) -> None:
        super().__init__(viewer)
        self.viewer, self.session = viewer, s
        c = viewer.info
        f = viewer.fonts
        self.title(tr("WebSnex · elimina la sessione"))
        self.resizable(False, False)
        self.transient(viewer)
        box = ctk.CTkFrame(self, fg_color=theme.PANEL, border_width=1, border_color=theme.BORDER, corner_radius=4)
        box.pack(fill="both", expand=True, padx=10, pady=10)
        ctk.CTkLabel(box, text=tr("ELIMINA LA SESSIONE {sid} · CASO {number}", sid=s.sid, number=c.number), font=f.title, text_color=theme.ERR,
                     anchor="w").pack(fill="x", padx=18, pady=(16, 4))
        size = 0
        for root, _d, names in os.walk(os.path.join(viewer.root_dir, s.sid)):
            size += sum(os.path.getsize(os.path.join(root, n)) for n in names)
        ctk.CTkLabel(box, text=(tr("Aperta {x}", x=_local(s.opened.get('local', '')))
                                + (tr(" · chiusa {x}", x=_local(s.closed.get('local', ''))) if s.closed else tr(" · NON chiusa"))
                                + tr(" · {n_evidence} prove, {n_notes} annotazioni · {x}", n_evidence=len(s.evidence), n_notes=len(s.notes), x=_size(size))),
                     font=f.body, text_color=theme.TEXT, anchor="w").pack(fill="x", padx=18, pady=(0, 6))
        ctk.CTkLabel(box, text=tr("La cartella della sessione viene cancellata. Le righe già scritte nel registro di "
                               "audit restano: in coda si aggiunge «sessione eliminata» con l'impronta di ogni file "
                               "eliminato, l'operatore, l'ora e il motivo. La catena di hash resta integra."),
                     font=f.small, text_color=theme.TEXT_DIM, justify="left", anchor="w", wraplength=480).pack(
            fill="x", padx=18, pady=(0, 8))
        ctk.CTkLabel(box, text=tr("MOTIVO (FINISCE NEL REGISTRO)"), font=f.caption, text_color=theme.TEXT_FAINT,
                     anchor="w").pack(fill="x", padx=18, pady=(4, 2))
        self.reason = ctk.CTkEntry(box, height=30, width=480, font=f.body,
                                   placeholder_text=tr("es. sessione di prova, pagina sbagliata"))
        self.reason.pack(fill="x", padx=18)
        row = ctk.CTkFrame(box, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=(14, 16))
        button(row, tr("Elimina la sessione…"), self._ok, danger=True).pack(side="right")
        button(row, tr("Annulla"), self.destroy).pack(side="right", padx=(0, 8))
        self.bind("<Escape>", lambda _e: self.destroy())
        self.reason.bind("<Return>", lambda _e: self._ok())
        self.update_idletasks()
        _center(self, viewer, self.winfo_reqwidth(), self.winfo_reqheight())
        self.after(60, lambda: frameless.style_titlebar(self, theme.BG, theme.TEXT_SOFT, theme.BORDER))
        self.after(80, lambda: (self.lift(), self.focus_force(), self.reason.focus_set())
                   if self.winfo_exists() else None)

    def _ok(self) -> None:
        sid, viewer = self.session.sid, self.viewer
        reason = self.reason.get().strip()
        self.destroy()
        confirm(viewer, tr("Elimina la sessione"),
                tr("La sessione {sid} del caso {number} verrà eliminata definitivamente dal disco, con tutti "
                   "i suoi file. L'operazione non si può annullare; resta annotata nel registro di audit del "
                   "caso.", sid=sid, number=viewer.info.number)
                + (tr("\n\nMotivo: {reason}", reason=reason) if reason else ""),
                tr("Elimina definitivamente"), lambda: viewer.do_delete(sid, reason), viewer.fonts)


# ====================================================================== consultazione
class CaseViewer(ctk.CTkToplevel):
    """Il caso in sola lettura: a sinistra le sessioni, al centro il contenuto, a destra l'anteprima."""

    SPECIAL = (("@case", "◆ Dati del caso e sigillo"), ("@reports", "◆ Report"), ("@audit", "◆ Registro di audit"))

    def __init__(self, app, case_root: str, origin: str = "") -> None:
        super().__init__(app)
        self.origin = origin
        self.app = app
        self.fonts = app.fonts
        self.root_dir = case_root
        self.info = cases.load_case(case_root)
        self.audit = cases.read_audit(case_root)
        self.items: list[dict] = []
        self._token = 0
        self._image = None
        self._current_item: dict | None = None
        self.title(tr("WebSnex · caso {number} · consultazione", number=self.info.number))
        self.minsize(1000, 600)
        _center(self, app, 1360, 820)
        self.after(250, lambda: theme.set_icon(self))
        theme.style_tables(self)
        self._build()
        self.after(60, lambda: frameless.style_titlebar(self, theme.BG, theme.TEXT_SOFT, theme.BORDER))
        self.after(100, lambda: (self.lift(), self.focus_force()) if self.winfo_exists() else None)
        first = self.info.sessions[0].sid if self.info.sessions else "@case"
        self.left.tree.selection_set(first)

    # ------------------------------------------------------------------ costruzione
    def _build(self) -> None:
        f = self.fonts
        self.configure(fg_color=theme.BG)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        head = ctk.CTkFrame(self, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 0))
        head.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(head, text=tr("WEBSNEX / CONSULTAZIONE · SOLA LETTURA"), anchor="w", font=f.caption,
                     text_color=theme.TEXT_FAINT, height=14).grid(row=0, column=0, sticky="w")
        title = tr("Caso {number}", number=self.info.number) + (f" · {self.info.case.get('case_title')}"
                                               if self.info.case.get("case_title") else "")
        ctk.CTkLabel(head, text=title, anchor="w", font=f.page).grid(row=1, column=0, sticky="w")
        badge = tr("■  SIGILLATO") if self.info.sealed else tr("●  APERTO")
        ctk.CTkLabel(head, text=badge, font=f.bold, text_color=theme.TEXT_SOFT if self.info.sealed else theme.OK,
                     fg_color=theme.PANEL, corner_radius=4, width=130, height=28).grid(row=1, column=1)
        sub = (tr("sigillato il {x} da {operator}", x=_local(self.info.seal.get('sealed_local', '')), operator=self.info.seal.get('operator', ''))
               if self.info.sealed else tr("caso aperto: qui si consulta soltanto, le nuove sessioni si aggiungono "
                                        "dal pannello principale"))
        ctk.CTkLabel(head, text=f"{sub}  ·  {self.origin or self.root_dir}", anchor="w", font=f.small,
                     text_color=theme.TEXT_DIM).grid(row=2, column=0, columnspan=2, sticky="w")

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew", padx=12, pady=(10, 12))
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=0, minsize=330)
        body.grid_columnconfigure(1, weight=3)
        body.grid_columnconfigure(2, weight=4)

        left = Card(body, tr("Sessioni"), f)
        left.grid(row=0, column=0, sticky="nsew")
        left.body.grid_columnconfigure(0, weight=1)
        left.body.grid_rowconfigure(0, weight=1)
        self.left = Table(left.body, (("name", "Sessione", 200, True, "w"), ("n", "Prove", 56, False, "center")),
                          tags={"special": theme.ACCENT, "open": theme.WARN, "deleted": theme.TEXT_DIM})
        self.left.grid(row=0, column=0, sticky="nsew")
        for key, label in ((k, tr(v)) for k, v in self.SPECIAL):
            if key == "@reports" and not os.path.isdir(os.path.join(self.root_dir, cases.REPORTS_DIR)):
                continue
            self.left.tree.insert("", "end", iid=key, values=(label, ""), tags=("special",))
        for s in self.info.sessions:
            label = s.sid + ("  (eliminata)" if s.deleted else "" if s.closed else tr("  (non chiusa)"))
            self.left.tree.insert("", "end", iid=s.sid, values=(label, len(s.evidence)),
                                  tags=(("deleted",) if s.deleted else () if s.closed else ("open",)))
        self.left.tree.bind("<<TreeviewSelect>>", lambda _e: self._pick_group())

        mid = Card(body, tr("Contenuto"), f)
        mid.grid(row=0, column=1, sticky="nsew", padx=(theme.GAP, 0))
        mid.body.grid_columnconfigure(0, weight=1)
        mid.body.grid_rowconfigure(1, weight=1)
        self.group_label = ctk.CTkLabel(mid.body, text="", anchor="w", font=f.small, text_color=theme.TEXT_DIM,
                                        justify="left")
        self.group_label.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        self.mid = Table(mid.body, (("seq", "#", 46, False, "e"), ("time", "Ora", 72, False, "w"),
                                    ("kind", "Tipo", 150, False, "w"), ("what", tr("File / descrizione"), 260, True, "w")),
                         tags={"file": theme.TEXT, "event": theme.TEXT_DIM, "warn": theme.WARN})
        self.mid.grid(row=1, column=0, sticky="nsew")
        self.mid.tree.bind("<<TreeviewSelect>>", lambda _e: self._pick_item())
        self.only_files = tk.BooleanVar(value=True)
        ctk.CTkSwitch(mid.body, text=tr("Solo prove e annotazioni"), variable=self.only_files, font=f.small,
                      command=self._pick_group).grid(row=2, column=0, sticky="w", pady=(6, 0))
        self.btn_del = button(mid.body, tr("✕  Elimina questa sessione…"), self._delete_session, danger=True, width=220)
        self.btn_del.grid(row=2, column=0, sticky="e", pady=(6, 0))
        self.btn_del.grid_remove()                 # solo per le sessioni di un caso aperto

        right = Card(body, tr("Anteprima"), f)
        right.grid(row=0, column=2, sticky="nsew", padx=(theme.GAP, 0))
        right.body.grid_columnconfigure(0, weight=1)
        right.body.grid_rowconfigure(1, weight=1)
        self.meta = ctk.CTkTextbox(right.body, height=128, font=f.small, wrap="word", fg_color=theme.INPUT)
        self.meta.grid(row=0, column=0, sticky="ew")
        self.meta.configure(state="disabled")
        self.view = ctk.CTkFrame(right.body, fg_color=theme.INPUT, corner_radius=4)
        self.view.grid(row=1, column=0, sticky="nsew", pady=(theme.GAP, 0))
        self.view.grid_columnconfigure(0, weight=1)
        self.view.grid_rowconfigure(0, weight=1)
        self.check_label = ctk.CTkLabel(right.body, text="", font=f.bold, text_color=theme.TEXT_SOFT, anchor="w")
        self.check_label.grid(row=2, column=0, sticky="ew", pady=(theme.GAP, 0))
        self.btn_copy = button(right.body, tr("Apri una copia con il programma predefinito"), self._open_copy, width=300)
        self.btn_copy.grid(row=3, column=0, sticky="w", pady=(4, 0))
        self.btn_copy.configure(state="disabled")
        self.btn_ws = button(right.body, tr("Analizza con Wireshark"), self._open_wireshark, width=300)
        self.btn_ws.grid(row=4, column=0, sticky="w", pady=(4, 0))
        self.btn_ws.configure(state="disabled")
        self._ws_tip = _Tooltip(self.btn_ws, self.fonts.small)
        self.btn_chain = button(right.body, tr("⛓  Controlla il registro"), self._check_chain, width=300)
        self.btn_chain.grid(row=5, column=0, sticky="w", pady=(4, 0))
        self.btn_chain.configure(state="disabled")   # si accende sul registro di audit
        self.chain_verdict = ctk.CTkLabel(right.body, text="", anchor="w", font=f.bold, corner_radius=4, height=34,
                                          justify="left", wraplength=420)
        self.chain_verdict.grid(row=6, column=0, sticky="ew", pady=(6, 0))
        self.chain_verdict.grid_remove()
        self._ws_tip.text = "" if tools.find_wireshark() else tr(WS_MISSING)

    # ------------------------------------------------------------------ eliminazione di una sessione
    def _delete_session(self) -> None:
        sel = self.left.tree.selection()
        s = next((x for x in self.info.sessions if sel and x.sid == sel[0]), None)
        if not s or s.deleted or self.info.sealed or self.origin:
            return
        manager = getattr(self.app, "case_manager", None)
        why = manager.can_delete_session(self.root_dir) if manager else tr("scheda Casi non disponibile")
        if why:
            self.group_label.configure(text=tr("Non posso eliminare la sessione: {why}.", why=why), text_color=theme.ERR)
            return
        DeleteSessionDialog(self, s)

    def do_delete(self, sid: str, reason: str) -> None:
        self.btn_del.configure(state="disabled")

        def reopen(msg: str) -> None:            # la consultazione rinasce dal disco, sulla sessione eliminata
            if not self.winfo_exists():
                return
            geo = self.geometry()
            app, root, origin = self.app, self.root_dir, self.origin
            self.destroy()
            v = CaseViewer(app, root, origin)
            v.geometry(geo)
            v.left.tree.selection_set(sid)
            v.left.tree.see(sid)
        self.app.case_manager.do_delete_session(self.info, sid, reason, after=reopen)

    # ------------------------------------------------------------------ gruppi (colonna di sinistra)
    def _pick_group(self) -> None:
        sel = self.left.tree.selection()
        if not sel:
            return
        key = sel[0]
        self.btn_del.grid_remove()
        if key == "@case":
            items, text = self._case_items(), tr("Dati del caso, case.json e (se sigillato) seal.json.")
        elif key == "@reports":
            items, text = self._report_items(), tr("Report creati nella cartella reports del caso.")
        elif key == "@audit":
            items = [self._event_item(r) for r in self.audit]
            text = tr("Registro di audit completo: {n_audit} operazioni.", n_audit=len(self.audit))
        else:
            s = next((x for x in self.info.sessions if x.sid == key), None)
            items, text = self._session_items(s) if s else [], ""
            if s and not s.deleted and not self.info.sealed and not self.origin:
                self.btn_del.grid()
            if s:
                text = ((tr("SESSIONE ELIMINATA il {x} da {operator}", x=_local(s.deleted.get('local', '')), operator=s.deleted.get('operator', ''))
                         + (f" ({s.deleted.get('reason')})" if s.deleted.get("reason") else "") + " · ")
                        if s.deleted else "") + (tr("Sessione {sid} · aperta {x} · ", sid=s.sid, x=_local(s.opened.get('local', ''))) +
                        (tr("chiusa {x} · {reason}", x=_local(s.closed.get('local', '')), reason=s.closed.get('reason', '')) if s.closed
                         else tr("NON chiusa")) + tr(" · {n_evidence} prove, {n_notes} annotazioni", n_evidence=len(s.evidence), n_notes=len(s.notes)))
        self.group_label.configure(text=text, text_color=theme.TEXT_DIM)
        self._current_item = None
        self.btn_chain.configure(state="normal" if self._is_audit_selected() else "disabled")
        paint_verdict(self.chain_verdict, None)
        self.items = items
        tree = self.mid.tree
        tree.delete(*tree.get_children())
        for i, it in enumerate(items):
            tree.insert("", "end", iid=str(i), values=(it.get("seq", ""), it.get("time", ""), it.get("kind", ""),
                                                       it.get("what", "")), tags=(it.get("tag", "event"),))
        if items:
            tree.selection_set("0")
        else:
            self._show_none()

    def _event_item(self, r: dict) -> dict:
        has_file = bool(r.get("file") or r.get("external_path"))
        return {"seq": r.get("seq", ""), "time": str(r.get("local", ""))[11:19],
                "kind": tr(report.EVENT_NAMES.get(r.get("event"), r.get("event", ""))),
                "what": self._short(r.get("file") or r.get("external_path")) if has_file else report.describe(r),
                "tag": "file" if has_file else ("warn" if r.get("error") else "event"), "row": r,
                "path": self._abs(r) if has_file else "", "sha256": (r.get("hashes") or {}).get("sha256", "")}

    @staticmethod
    def _short(rel) -> str:
        """Il file senza la cartella della sessione (gia' scelta a sinistra)."""
        rel = str(rel or "")
        head, _, rest = rel.partition("/")
        return rest if rest and head[:8].isdigit() else rel

    def _abs(self, r: dict) -> str:
        if r.get("external_path"):
            return str(r["external_path"])
        return os.path.join(self.root_dir, str(r.get("file", "")).replace("/", os.sep))

    def _session_items(self, s: cases.SessionInfo) -> list[dict]:
        rows = s.rows
        if self.only_files.get():
            rows = [r for r in rows if r.get("file") or r.get("external_path") or r.get("event") in
                    ("nota", "sessione_eliminata")]
        items = [self._event_item(r) for r in rows]
        if s.deleted:
            for it in items:
                it["deleted"] = True
            items.sort(key=lambda it: 0 if (it.get("row") or {}).get("event") == "sessione_eliminata" else 1)
        for name in ("manifest.json", "manifest.json.sha256", "manifest.json.p7s", "manifest.json.tsr"):  # non eventi
            p = os.path.join(self.root_dir, s.sid, name)
            if os.path.isfile(p):
                items.append({"seq": "", "time": "", "kind": tr("Manifest della sessione"), "what": f"{s.sid}/{name}",
                              "tag": "file", "path": p, "sha256": s.seal.get("manifest_sha256", "")
                              if name == "manifest.json" else "", "row": None})
        return items

    def _seal_hash(self, rel: str) -> str:
        return next((f.get("sha256", "") for f in self.info.seal.get("files", []) if f.get("file") == rel), "")

    def _case_items(self) -> list[dict]:
        items = [{"seq": "", "time": "", "kind": tr("Riepilogo"), "what": tr("Dati del caso"), "tag": "event",
                  "text": self._case_text(), "row": None}]
        for name in ("case.json", cases.SEAL_FILE, cases.SEAL_FILE + ".sha256", cases.AUDIT_FILE):
            p = os.path.join(self.root_dir, name)
            if os.path.isfile(p):
                items.append({"seq": "", "time": "", "kind": tr("File del caso"), "what": name, "tag": "file", "path": p,
                              "sha256": self._seal_hash(name), "row": None})
        return items

    def _case_text(self) -> str:
        c, k = self.info, self.info.case
        lines = [tr("Caso {number}", number=c.number), ""]
        for key, label in report.CASE_LABELS + report.OPERATOR_LABELS:
            if k.get(key):
                lines.append(f"{label}: {k.get(key)}")
        lines += ["", tr("Sessioni: {n_sessions}", n_sessions=len(c.sessions)), tr("Operazioni nel registro di audit: {n_audit}", n_audit=len(self.audit))]
        if c.sealed:
            s = c.seal
            lines += ["", tr("SIGILLO DEL CASO"), tr("Sigillato il {x} (UTC {sealed_utc}) da {operator}", x=_local(s.get('sealed_local', '')), sealed_utc=s.get('sealed_utc', ''), operator=s.get('operator', '')),
                      tr("File sotto sigillo: {n_files}", n_files=len(s.get('files', []))),
                      tr("Ultima impronta del registro prima del sigillo: {audit_head}", audit_head=s.get('audit_head', ''))]
            v = s.get("verification") or {}
            lines.append(tr("Verifica al sigillo: registro {x} ({chain}), file con problemi: {problems}", x='integro' if v.get('chain_ok') else 'ALTERATO', chain=v.get('chain', ''), problems=v.get('problems', 0)))
            for r in s.get("reports", []):
                if r.get("file", "").endswith(".pdf"):
                    lines.append(tr("Report: {file}  sha256 {sha256}", file=r.get('file'), sha256=r.get('sha256', '')))
            last = next((r for r in reversed(self.audit) if r.get("event") == "caso_sigillato"), {})
            if last:
                lines.append(tr("Riga del sigillo nel registro: #{seq}  seal.json sha256 {seal_sha256}", seq=last.get('seq'), seal_sha256=last.get('seal_sha256', '')))
            lines += ["", tr("«Verifica il sigillo» nella scheda Casi ricalcola tutte le impronte.")]
        return "\n".join(lines)

    def _report_items(self) -> list[dict]:
        folder = os.path.join(self.root_dir, cases.REPORTS_DIR)
        out = []
        recorded = {str(r.get("file")): r for r in self.audit if r.get("event") == "report"}
        try:
            names = sorted(os.listdir(folder), reverse=True)
        except OSError:
            names = []
        for n in names:
            rel = f"{cases.REPORTS_DIR}/{n}"
            r = recorded.get(rel)
            out.append({"seq": r.get("seq", "") if r else "", "time": str(r.get("local", ""))[:16].replace("T", " ")
                        if r else "", "kind": tr("Report PDF") if n.endswith(".pdf") else "File", "what": rel,
                        "tag": "file", "path": os.path.join(folder, n), "row": r,
                        "sha256": ((r.get("hashes") or {}).get("sha256", "") if r else "") or self._seal_hash(rel)})
        return out

    # ------------------------------------------------------------------ anteprima
    def _pick_item(self) -> None:
        sel = self.mid.tree.selection()
        if not sel:
            return
        try:
            it = self.items[int(sel[0])]
        except (ValueError, IndexError):
            return
        self._current_item = it
        self._token += 1
        token = self._token
        path = it.get("path", "")
        meta = []
        if path:
            meta.append(tr("File: {x}", x=(it.get('row') or {}).get('file') or it.get('what')))
            try:
                meta.append(tr("Dimensione: {x}", x=_size(os.path.getsize(path))))
            except OSError:
                meta.append(tr("FILE ELIMINATO CON LA SESSIONE") if it.get("deleted") else tr("FILE MANCANTE"))
            if it.get("sha256"):
                meta.append(tr("SHA-256 annotato: {sha256}", sha256=it['sha256']))
        r = it.get("row") or {}
        if r:
            meta.append(tr("Evento #{seq} · {x} (UTC {utc}) · {operator}", seq=r.get('seq'), x=_local(r.get('local', '')), utc=r.get('utc', ''), operator=r.get('operator', '')))
            for key, label in (("url", "Pagina"), ("title", "Titolo"), ("note", "Annotazione")):
                if r.get(key):
                    meta.append(f"{label}: {r.get(key)}")
            if r.get("descr"):
                meta.append(str(r.get("descr")))
        self._set_meta("\n".join(meta) if meta else it.get("what", ""))
        self.btn_copy.configure(state="normal" if path and os.path.isfile(path) else "disabled")
        self.btn_chain.configure(state="normal" if self._is_audit_selected() else "disabled")
        is_pcap = path.lower().endswith((".pcapng", ".pcap")) and os.path.isfile(path)
        has_ws = bool(tools.find_wireshark())
        self.btn_ws.configure(state="normal" if is_pcap and has_ws else "disabled")
        self._ws_tip.text = "" if has_ws else tr(WS_MISSING)
        self.check_label.configure(text="")
        if path and os.path.isfile(path):
            self._verify_async(path, it.get("sha256", ""), token)
            self._show_file(path)
        elif it.get("text"):
            self._show_text(it["text"])
        elif r:
            self._show_text(json.dumps(r, indent=1, ensure_ascii=False))
        else:
            self._show_none()

    def _set_meta(self, text: str) -> None:
        self.meta.configure(state="normal")
        self.meta.delete("1.0", "end")
        self.meta.insert("1.0", text)
        self.meta.configure(state="disabled")

    def _clear_view(self) -> None:
        for w in self.view.winfo_children():
            w.destroy()
        self._image = None

    def _show_none(self) -> None:
        self._clear_view()
        ctk.CTkLabel(self.view, text=tr("nessun contenuto da mostrare"), font=self.fonts.small,
                     text_color=theme.TEXT_FAINT).grid(row=0, column=0)

    def _show_text(self, text: str, note: str = "") -> None:
        self._clear_view()
        box = ctk.CTkTextbox(self.view, font=self.fonts.mono, wrap="char", fg_color=theme.INPUT)
        box.grid(row=0, column=0, sticky="nsew")
        box.insert("1.0", (note + "\n\n" if note else "") + text)
        box.configure(state="disabled")             # sola lettura

    def _show_file(self, path: str) -> None:
        ext = os.path.splitext(path)[1].lower()
        if ext in IMAGE_EXT:
            self._show_image(path)
        elif ext in TEXT_EXT:
            try:
                with open(path, "rb") as fh:
                    data = fh.read(MAX_TEXT + 1)
            except OSError as e:
                self._show_text(tr("file non leggibile: {e}", e=e))
                return
            note = tr("[anteprima troncata: il file è più lungo]") if len(data) > MAX_TEXT else ""
            text = data[:MAX_TEXT].decode("utf-8", errors="replace")
            if any(len(line) > MAX_LINE for line in text.split("\n", 200)[:200]) or len(text) > MAX_TEXT_LONG:
                lines, cut = [], 0
                for line in text[:MAX_TEXT_LONG].split("\n"):
                    if len(line) > MAX_LINE:
                        cut += 1
                        line = line[:MAX_LINE] + tr(" …[riga troncata: {n} caratteri]", n=len(line))
                    lines.append(line)
                text = "\n".join(lines)
                if cut or len(data) > MAX_TEXT_LONG:
                    note = tr("[anteprima ridotta: righe molto lunghe o file grande. «Apri una copia» mostra il file "
                              "intero con il programma predefinito]")
            self._show_text(text, note)
        elif ext in VIDEO_EXT:
            self._show_message("▶", tr("Video / audio"),
                               tr("Il lettore di WebSnex non riproduce video. «Apri una copia» crea una copia del file in "
                               "work/consultazione (con verifica dell'impronta) e la apre con il lettore predefinito: "
                               "l'originale nella cartella del caso non viene toccato."))
        elif ext == ".pdf":
            self._show_message("⎙", tr("Documento PDF"),
                               tr("«Apri una copia» lo apre con il lettore PDF predefinito, da una copia verificata."))
        else:
            self._show_hex(path)

    def _show_message(self, glyph: str, title: str, text: str) -> None:
        self._clear_view()
        box = ctk.CTkFrame(self.view, fg_color="transparent")
        box.grid(row=0, column=0)
        ctk.CTkLabel(box, text=glyph, font=(theme.mono_font(), 40), text_color=theme.ACCENT).pack()
        ctk.CTkLabel(box, text=title, font=self.fonts.bold, text_color=theme.TEXT).pack(pady=(4, 6))
        ctk.CTkLabel(box, text=text, font=self.fonts.small, text_color=theme.TEXT_DIM, wraplength=420,
                     justify="center").pack(padx=20)

    def _show_hex(self, path: str) -> None:
        try:
            with open(path, "rb") as fh:
                data = fh.read(1024)
        except OSError as e:
            self._show_text(tr("file non leggibile: {e}", e=e))
            return
        lines = []
        for i in range(0, len(data), 16):
            chunk = data[i:i + 16]
            hexpart = " ".join(f"{b:02x}" for b in chunk)
            text = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
            lines.append(f"{i:08x}  {hexpart:<47}  {text}")
        self._show_text("\n".join(lines), tr("[file binario: primi 1024 byte in esadecimale; «Apri una copia» per "
                                          "leggerlo con il programma adatto, es. Wireshark per i pcapng]"))

    def _show_image(self, path: str) -> None:
        self._clear_view()
        try:
            from PIL import Image

            Image.MAX_IMAGE_PIXELS = None
            with Image.open(path) as im:
                im.load()
                full = (im.width, im.height)
                scale = theme.scaling(self.view) or 1.0
                width = max(240, self.view.winfo_width() - int(30 * scale))     # pixel reali dello schermo
                if im.width > width:
                    im = im.resize((width, max(1, round(im.height * width / im.width))))
                cut = im.height > MAX_IMAGE_HEIGHT
                if cut:
                    im = im.crop((0, 0, im.width, MAX_IMAGE_HEIGHT))
                im = im.convert("RGB")
        except Exception as e:  # noqa: BLE001
            self._show_text(tr("immagine non leggibile: {e}", e=e))
            return
        frame = ctk.CTkScrollableFrame(self.view, fg_color=theme.INPUT, corner_radius=0)
        frame.grid(row=0, column=0, sticky="nsew")
        ctk.CTkLabel(frame, text=f"{full[0]} × {full[1]} px" + (tr("  ·  immagine lunga: qui la parte alta, «Apri una "
                                                              "copia» per vederla intera") if cut else ""),
                     font=self.fonts.tiny, text_color=theme.TEXT_DIM).pack(anchor="w", padx=4, pady=(2, 4))
        size = (max(1, round(im.width / scale)), max(1, round(im.height / scale)))
        self._image = ctk.CTkImage(light_image=im, dark_image=im, size=size)
        ctk.CTkLabel(frame, text="", image=self._image).pack(anchor="n")

    def _verify_async(self, path: str, want: str, token: int) -> None:
        if not want:
            self.check_label.configure(text=tr("impronta non annotata"), text_color=theme.TEXT_DIM)
            return
        self.check_label.configure(text=tr("verifico l'impronta…"), text_color=theme.TEXT_SOFT)

        def run():
            try:
                got = custody.file_hashes(path)["sha256"]
                text, color = ((tr("✓ impronta verificata"), theme.OK) if got == want
                               else (tr("✗ IMPRONTA NON COINCIDE"), theme.ERR))
            except OSError as e:
                text, color = tr("non leggibile: {e}", e=e), theme.ERR

            def show():
                if self.winfo_exists() and token == self._token:
                    self.check_label.configure(text=text, text_color=color)
            self.app.ui(show)
        threading.Thread(target=run, daemon=True).start()

    def _is_audit_selected(self) -> bool:
        sel = self.left.tree.selection()
        if sel and sel[0] == "@audit":
            return True
        path = (self._current_item or {}).get("path", "")
        return bool(path) and os.path.basename(path) == cases.AUDIT_FILE

    def _check_chain(self) -> None:
        """Ricalcola la catena di hash del registro di audit del caso che si sta consultando."""
        self.btn_chain.configure(state="disabled")
        paint_verdict(self.chain_verdict, None)
        path = os.path.join(self.root_dir, cases.AUDIT_FILE)

        def run():
            try:
                ok, text = custody.verify(path)
            except (OSError, ValueError) as e:
                ok, text = False, tr("non leggibile: {e}", e=e)

            def show():
                if not self.winfo_exists():
                    return
                paint_verdict(self.chain_verdict, ok,
                              (tr("Registro integro: ") if ok else tr("REGISTRO ALTERATO: ")) + text)
                self.btn_chain.configure(state="normal" if self._is_audit_selected() else "disabled")
            self.app.ui(show)
        threading.Thread(target=run, daemon=True).start()

    def _open_wireshark(self) -> None:
        """Copia verificata della cattura (e delle chiavi TLS della stessa sessione) in work/consultazione,
        aperta in Wireshark con le chiavi: il traffico cifrato si legge in chiaro, l'originale non si tocca."""
        it = self._current_item or {}
        path = it.get("path", "")
        if not path or not os.path.isfile(path):
            return
        if not tools.find_wireshark():
            self.check_label.configure(text=tr("Wireshark non trovato: scaricalo dalla scheda Componenti o installalo "
                                            "sul PC"), text_color=theme.ERR)
            return
        sub = os.path.join(WORK_DIR, "consultazione", _safe(self.info.number))
        rel = os.path.relpath(path, self.root_dir) if path.startswith(self.root_dir) else os.path.basename(path)
        dest = os.path.join(sub, rel)
        keys = os.path.join(os.path.dirname(path), "tls-keys.log")
        keys_dest = os.path.join(os.path.dirname(dest), "tls-keys.log")
        self.check_label.configure(text=tr("copio e apro Wireshark…"), text_color=theme.TEXT_SOFT)

        def copy(src, dst):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if os.path.exists(dst):
                os.chmod(dst, 0o644)
            shutil.copyfile(src, dst)
            if custody.file_hashes(dst)["sha256"] != custody.file_hashes(src)["sha256"]:
                raise OSError(tr("la copia di {x} non coincide con l'originale", x=os.path.basename(src)))

        def run():
            try:
                copy(path, dest)
                with_keys = os.path.isfile(keys)
                if with_keys:
                    copy(keys, keys_dest)
                tools.open_in_wireshark(dest, keys_dest if with_keys else "")
                text = tr("Wireshark aperto su una copia identica all'originale") + \
                       (tr(", con le chiavi TLS della sessione") if with_keys else tr(" (nessuna chiave TLS nella sessione)"))
                color = theme.OK
            except Exception as e:  # noqa: BLE001
                text, color = tr("analisi non avviata: {e}", e=e), theme.ERR

            def show():
                if self.winfo_exists():
                    self.check_label.configure(text=text, text_color=color)
            self.app.ui(show)
        threading.Thread(target=run, daemon=True).start()

    def _open_copy(self) -> None:
        """Copia di lavoro in work/consultazione, verificata, aperta con il programma predefinito."""
        it = self._current_item or {}
        path = it.get("path", "")
        if not path or not os.path.isfile(path):
            return
        sub = os.path.join(WORK_DIR, "consultazione", _safe(self.info.number))
        rel = os.path.relpath(path, self.root_dir) if path.startswith(self.root_dir) else os.path.basename(path)
        dest = os.path.join(sub, rel)
        self.check_label.configure(text=tr("copio…"), text_color=theme.TEXT_SOFT)

        def run():
            try:
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                if os.path.exists(dest):
                    os.chmod(dest, 0o644)
                shutil.copyfile(path, dest)
                same = custody.file_hashes(dest)["sha256"] == custody.file_hashes(path)["sha256"]
                if not same:
                    raise OSError(tr("la copia non coincide con l'originale"))
                _open_external(dest)
                text, color = tr("copia aperta (identica all'originale)"), theme.OK
            except Exception as e:  # noqa: BLE001
                text, color = tr("copia non riuscita: {e}", e=e), theme.ERR

            def show():
                if self.winfo_exists():
                    self.check_label.configure(text=text, text_color=color)
            self.app.ui(show)
        threading.Thread(target=run, daemon=True).start()
