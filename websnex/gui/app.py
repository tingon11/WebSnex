# WebSnex — interfaccia grafica.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Finestra principale di WebSnex: il pannello di configurazione.

Intestazione (logo, caso, stato) che fa da barra del titolo, colonna dei
comandi a sinistra, al centro le schede della configurazione, piede con lo stato.
Il browser forense e la finestra della sessione si aprono a parte (gui/session.py).

    python gui.py
"""
from __future__ import annotations

import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import tkinter as tk
import traceback
from tkinter import filedialog

import customtkinter as ctk

from .. import __version__, capture, cases, dnsconf, firefox, ntp, pki, report, terms, tools, tor
from ..acquisition import _safe
from ..acquisition import Acquisition
from ..i18n import LANGUAGES, language, set_language, tr
from ..paths import BRANDING_DIR, CONFIG_FILE, DEFAULT_CASES_DIR, TOOLS_DIR, writable
from ..settings import CASE_FIELDS, PROFILE_MODES, PROXY_MODES, SESSION_FIELDS, Settings
from . import frameless, theme, welcome
from .cases import CaseManager
from .session import SessionWindow
from .widgets import Card, StatCard, TabBar, ask_password, button, caption, confirm, rule, window_buttons

APP_NAME = "WebSnex"
CREDITS = "Andrea Cumini - andrea@osintinfo.net - www.osintinfo.net"
DEFAULT_SIZE = "1280x800"
MIN_SIZE = (1040, 660)
SIDE_WIDTH = 228
SOON = "  · in arrivo"
TABS = (("general", "Generale"), ("cases", "Casi"), ("case", "Caso corrente"), ("output", "Destinazione"), ("net", "Percorso di rete"), ("evidence", "Prove"),
        ("seal", "Sigilli"), ("time", "Tempo e firma"), ("browser", "Browser"), ("tools", "Componenti"))


# Le voci del menu di sinistra: Casi e Caso corrente sono pagine intere, Configurazione apre le schede
NAV = (("cases", "☰  Casi"), ("case", "▸  Caso corrente"), ("config", "⚙  Configurazione"))
CONFIG_TABS = tuple(t for t in TABS if t[0] not in ("cases", "case"))
PAGE_TITLES = {"cases": ("WEBSNEX / CASI", "Casi"), "case": ("WEBSNEX / CASO CORRENTE", "Caso corrente"),
               "config": ("WEBSNEX / CONFIGURAZIONE", "Prepara l'acquisizione")}


class EntryVar:
    """Il testo di una casella, con get/set come una variabile Tk (che in CustomTkinter spegne il segnaposto)."""

    def __init__(self, entry: ctk.CTkEntry) -> None:
        self.entry = entry

    def get(self) -> str:
        return self.entry.get()

    def set(self, value: str) -> None:
        locked = self.entry.cget("state") == "disabled"
        if locked:
            self.entry.configure(state="normal")
        self.entry.delete(0, "end")
        self.entry.insert(0, value)
        if locked:
            self.entry.configure(state="disabled")


# Il minimo per avviare una sessione: senza questi il browser non parte
REQUIRED_FIELDS = (("case_number", "numero del caso"), ("case_title", "oggetto"), ("operator_name", "operatore"))
# I dati del caso (riquadro «Il caso»): dopo la prima sessione non si modificano piu'
LOCKED_FIELDS = ("case_number", "case_title", "authority", "assignment", "party", "case_notes")


def check_url(text: str) -> tuple[str, str]:
    """Indirizzo da aprire nella nuova sessione: (url normalizzato, "") se valido, altrimenti ("", motivo).
    Solo http/https, host con dominio valido (anche internazionale), IPv4/IPv6 o localhost. Nessun controllo
    di rete: dice se l'indirizzo è ben formato, non se il sito risponde."""
    import ipaddress
    from urllib.parse import urlsplit
    url = text.strip()
    if not url:
        return "", tr("manca l'indirizzo")
    if any(ch.isspace() for ch in url):
        return "", tr("contiene spazi")
    if not re.match(r"^[a-z][a-z0-9+.-]*://", url, re.I):
        if re.match(r"^[a-z][a-z0-9+.-]*:(?!\d)", url, re.I) and not re.match(r"^[^:/]+:\d", url):
            return "", tr("si possono aprire solo indirizzi http:// o https://")
        url = "https://" + url
    try:
        parts = urlsplit(url)
        port = parts.port                                # solleva ValueError se la porta non è valida
    except ValueError:
        return "", tr("porta o host non validi")
    if parts.scheme.lower() not in ("http", "https"):
        return "", tr("si possono aprire solo indirizzi http:// o https://")
    if parts.username or parts.password:
        return "", tr("non indicare nome utente o password nell'indirizzo")
    host = parts.hostname or ""
    if not host:
        return "", tr("manca il nome del sito")
    if port == 0:
        return "", tr("porta non valida")
    try:
        ipaddress.ip_address(host)
        return url, ""
    except ValueError:
        pass
    if re.fullmatch(r"[\d.]+", host):
        return "", tr("indirizzo IP non valido")
    if host == "localhost":
        return url, ""
    try:
        ascii_host = host.rstrip(".").encode("idna").decode("ascii")
    except UnicodeError:
        return "", tr("nome del sito non valido")
    labels = ascii_host.split(".")
    if len(labels) < 2:
        return "", tr("manca il dominio (es. .it, .com)")
    for lab in labels:
        if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", lab, re.I):
            return "", tr("«{x}» non è un nome valido", x=lab or '(vuoto)')
    tld = labels[-1]
    if not (re.fullmatch(r"[a-z]{2,63}", tld, re.I) or tld.lower().startswith("xn--")):
        return "", tr("dominio «.{tld}» non valido", tld=tld)
    return url, ""


class ChoiceVar:
    """Scelta a segmenti: mostra il valore tradotto, restituisce quello salvato in config.json."""

    def __init__(self, var: tk.StringVar, values) -> None:
        self.var, self.values = var, tuple(values)

    def get(self) -> str:
        shown = self.var.get()
        return next((v for v in self.values if tr(v) == shown), shown)

    def set(self, value: str) -> None:
        self.var.set(tr(value))


class App(ctk.CTk):
    def __init__(self) -> None:
        theme.apply()
        super().__init__()
        self.title(APP_NAME)
        self.settings = Settings.load(CONFIG_FILE)
        set_language(self.settings.language or "it")
        self.minsize(*MIN_SIZE)
        self.geometry(DEFAULT_SIZE)
        theme.set_icon(self)
        self.frameless = frameless.make_frameless(self, border_color=theme.BORDER)
        # prima apertura (o disclaimer nuovo): scelta della lingua, poi disclaimer, poi il programma
        need_lang = not self.settings.language
        if need_lang or self.settings.terms_accepted != terms.TERMS_VERSION:
            self.withdraw()
            welcome.run(self, self.settings, need_lang, on_accept=self._after_welcome, on_reject=self.destroy)
            return
        self._init_rest()

    def _after_welcome(self) -> None:
        """Disclaimer accettato: salva lingua e accettazione, mostra la finestra principale e completa l'avvio."""
        self.settings.save(CONFIG_FILE)
        set_language(self.settings.language)
        self.deiconify()
        self._init_rest()

    def _init_rest(self) -> None:
        self.fonts = theme.Fonts()
        self.ui_queue: queue.Queue = queue.Queue()
        self.vars: dict = {}
        self.acq: Acquisition | None = None
        self.session: SessionWindow | None = None
        self.ff: firefox.FirefoxInfo | None = None
        self.ntp_text = tr("non verificata")
        self._summary_job = None
        self.report_callback_exception = self._tk_exception
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self._build()
        self._show_tab("cases")
        self._detect_firefox()
        self._tool_status()
        self._capture_status()
        self._refresh_summary()
        self._apply_case_lock()
        self.after(100, self._pump)
        if self.settings.ntp_check:
            self.after(600, self._check_ntp)

    # ================================================================ costruzione
    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self._build_header()
        rule(self, True).grid(row=1, column=0, sticky="ew")

        body = ctk.CTkFrame(self, fg_color=theme.BG, corner_radius=0)
        body.grid(row=2, column=0, sticky="nsew")
        body.grid_columnconfigure(2, weight=1)
        body.grid_rowconfigure(0, weight=1)
        self._build_side(body)
        rule(body, False).grid(row=0, column=1, sticky="ns")

        main = ctk.CTkFrame(body, fg_color=theme.BG, corner_radius=0)
        main.grid(row=0, column=2, sticky="nsew")
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(3, weight=1)

        head = ctk.CTkFrame(main, fg_color="transparent", corner_radius=0)
        head.grid(row=0, column=0, sticky="ew", padx=22, pady=(14, 0))
        self.head_caption = ctk.CTkLabel(head, text=tr("WEBSNEX / CONFIGURAZIONE"), anchor="w",
                                         font=self.fonts.caption, text_color=theme.TEXT_FAINT, height=14)
        self.head_caption.pack(anchor="w")
        self.head_title = ctk.CTkLabel(head, text=tr("Prepara l'acquisizione"), anchor="w", font=self.fonts.page,
                                       text_color=theme.TEXT)
        self.head_title.pack(anchor="w")
        self.hint_label = ctk.CTkLabel(main, text="", font=self.fonts.small, text_color=theme.WARN,
                                       anchor="w", justify="left")
        self.hint_label.grid(row=1, column=0, sticky="ew", padx=22, pady=(6, 0))
        self.hint_label.grid_remove()

        # riepilogo in alto: cosa finirà nel registro di audit
        stats = ctk.CTkFrame(main, fg_color="transparent", corner_radius=0)
        stats.grid(row=2, column=0, sticky="ew", padx=14, pady=(10, 0))
        self.stats = stats                               # nella pagina Casi sparisce: più spazio all'elenco
        small = ctk.CTkFont(family=theme.mono_font(), size=15, weight="bold")
        self.c_case = StatCard(stats, tr("Caso"), self.fonts)
        self.c_operator = StatCard(stats, tr("Operatore"), self.fonts)
        self.c_browser = StatCard(stats, tr("Motore"), self.fonts)
        self.c_net = StatCard(stats, tr("Uscita in rete"), self.fonts)
        self.c_time = StatCard(stats, tr("Orologio"), self.fonts)
        for i, c in enumerate((self.c_case, self.c_operator, self.c_browser, self.c_net, self.c_time)):
            c.value.configure(font=small, height=28)
            c.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else theme.GAP, 0))
            stats.grid_columnconfigure(i, weight=1, uniform="stat")

        content = ctk.CTkFrame(main, fg_color="transparent", corner_radius=0)
        content.grid(row=3, column=0, sticky="nsew", padx=14, pady=(theme.GAP, 12))
        content.grid_columnconfigure(0, weight=1)
        content.grid_rowconfigure(1, weight=1)
        self.tabbar = TabBar(content, self.fonts, [(k, tr(t)) for k, t in CONFIG_TABS], self._show_tab)
        self._config_tab = CONFIG_TABS[0][0]
        self.tabbar.grid(row=0, column=0, sticky="w")
        self.pages: dict[str, ctk.CTkScrollableFrame] = {}
        for key, _label in TABS:
            if key == "cases":                 # la tabella dei casi ha la sua barra di scorrimento
                page = ctk.CTkFrame(content, fg_color="transparent", corner_radius=0)
                page.grid_columnconfigure(0, weight=1)
                page.grid_rowconfigure(0, weight=1)
                self.pages[key] = page
                continue
            page = ctk.CTkScrollableFrame(content, fg_color="transparent", corner_radius=0)
            page.grid_columnconfigure(0, weight=1, uniform="col")
            page.grid_columnconfigure(1, weight=1, uniform="col")
            self.pages[key] = page
        self._build_pages()
        self.case_manager = CaseManager(self.pages["cases"], self)
        self.case_manager.grid(row=0, column=0, sticky="nsew")

        rule(self, True).grid(row=3, column=0, sticky="ew")
        self._build_footer()

    def _build_header(self) -> None:
        """Intestazione: logo, caso, stato. Fa anche da barra del titolo."""
        header = ctk.CTkFrame(self, fg_color=theme.BG, corner_radius=0, height=50)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        header.grid_columnconfigure(2, weight=1)
        header.grid_rowconfigure(0, weight=1)

        brand = ctk.CTkFrame(header, fg_color="transparent")
        brand.grid(row=0, column=0, sticky="w", padx=(18, 0))
        logo = theme.logo(17)
        if logo is not None:
            name = ctk.CTkLabel(brand, text="", image=logo)
        else:
            name = ctk.CTkLabel(brand, text=APP_NAME.upper(), font=(theme.mono_font(), 15, "bold"))
        name.pack(side="left")
        version = ctk.CTkLabel(brand, text=f"   v{__version__}", font=(theme.mono_font(), 10),
                               text_color=theme.TEXT_DIM)
        version.pack(side="left", pady=(3, 0))
        subtitle = ctk.CTkLabel(brand, text="  ·  web forensics", font=(theme.mono_font(), 10),
                                text_color=theme.TEXT_FAINT)
        subtitle.pack(side="left", pady=(3, 0))

        chip = ctk.CTkFrame(header, fg_color=theme.PANEL, corner_radius=4, border_width=1,
                            border_color=theme.BORDER, height=32)
        chip.grid(row=0, column=1, sticky="w", padx=(20, 0))
        tag = ctk.CTkLabel(chip, text=tr("CASO"), font=self.fonts.caption, text_color=theme.TEXT_FAINT)
        tag.pack(side="left", padx=(10, 6), pady=2)
        self.case_chip = ctk.CTkLabel(chip, text="—", width=230, height=24, anchor="w",
                                      font=self.fonts.bold, text_color=theme.TEXT)
        self.case_chip.pack(side="left", pady=3, padx=(0, 10))

        spacer = ctk.CTkFrame(header, fg_color="transparent", height=1)
        spacer.grid(row=0, column=2, sticky="ew")

        right = ctk.CTkFrame(header, fg_color="transparent")
        right.grid(row=0, column=3, sticky="e", padx=(0, 12))
        self.mode_label = ctk.CTkLabel(right, text="GECKO  ·  BIDI", font=self.fonts.caption,
                                       text_color=theme.TEXT_DIM)
        self.mode_label.pack(side="left", padx=(0, 14))
        self.state_dot = ctk.CTkLabel(right, text="●", font=(theme.mono_font(), 12), text_color=theme.TEXT_FAINT)
        self.state_dot.pack(side="left", padx=(0, 6))
        self.state_label = ctk.CTkLabel(right, text=tr("Browser fermo"), font=self.fonts.bold,
                                        text_color=theme.TEXT_SOFT)
        self.state_label.pack(side="left")

        if self.frameless:
            window_buttons(self, header, self._on_close).grid(row=0, column=4, sticky="ne", padx=(4, 0))
            for w in (header, brand, name, version, subtitle, spacer, right, tag, chip, self.case_chip,
                      self.mode_label, self.state_dot, self.state_label):
                frameless.enable_drag(self, w)

    def _build_side(self, body) -> None:
        """Colonna dei comandi, a sinistra."""
        side = ctk.CTkFrame(body, fg_color=theme.PANEL, corner_radius=0, width=SIDE_WIDTH)
        side.grid(row=0, column=0, sticky="ns")
        side.grid_propagate(False)
        side.grid_columnconfigure(0, weight=1)
        r = 0

        def section(text, top=16):
            nonlocal r
            caption(side, text, self.fonts).grid(row=r, column=0, sticky="ew", padx=20, pady=(top, 8))
            r += 1

        def place(widget, pady=3):
            nonlocal r
            widget.grid(row=r, column=0, sticky="ew", padx=14, pady=pady)
            r += 1

        section(tr("Lavoro"))
        self.nav: dict[str, ctk.CTkButton] = {}
        for key, label in NAV:
            b = ctk.CTkButton(side, text=tr(label), anchor="w", height=36, corner_radius=4, border_width=0,
                              fg_color="transparent", hover_color=theme.HOVER, text_color=theme.TEXT_SOFT,
                              font=(theme.ui_font(), 13, "bold"),
                              command=lambda k=key: self._show_tab(self._config_tab if k == "config" else k))
            self.nav[key] = b
            place(b, pady=1)

        section(tr("Strumenti"))
        place(button(side, tr("Salva configurazione"), self._save))
        place(button(side, tr("Apri cartella dei casi"), lambda: self.open_dir(self._cases_dir())))
        place(button(side, tr("📖  Manuale"), self.open_manual))

        section(tr("Verifiche"))
        place(button(side, tr("◷  Confronta l'ora con NTP"), self._check_ntp))
        place(button(side, tr("Aggiorna lo stato dei componenti"), self._detect_firefox))

        section(tr("Stato"))
        box = ctk.CTkFrame(side, fg_color=theme.PANEL_2, corner_radius=4, border_width=1,
                           border_color=theme.BORDER)
        place(box)
        box.grid_columnconfigure(2, weight=1)
        self.status_rows = {}
        keys = ("GECKO", "CANALE", "RETE", "ORA", "DISCO")
        for i, key in enumerate(keys):
            dot = ctk.CTkLabel(box, text="●", font=(theme.mono_font(), 11), text_color=theme.TEXT_FAINT, width=12)
            dot.grid(row=i, column=0, padx=(10, 6), pady=(8 if i == 0 else 2, 8 if i == len(keys) - 1 else 2))
            ctk.CTkLabel(box, text=tr(key), font=self.fonts.caption, text_color=theme.TEXT_FAINT, width=52,
                         anchor="w").grid(row=i, column=1, sticky="w")
            val = ctk.CTkLabel(box, text="—", font=self.fonts.small, text_color=theme.TEXT_SOFT, anchor="w")
            val.grid(row=i, column=2, sticky="ew", padx=(0, 8))
            self.status_rows[key] = (dot, val)
        side.grid_rowconfigure(r, weight=1)
        r += 1
        ctk.CTkLabel(side, text=tr("profilo isolato · catena di hash"), font=self.fonts.tiny,
                     text_color=theme.TEXT_FAINT).grid(row=r, column=0, sticky="w", padx=20, pady=12)

    # ---------------------------------------------------------------- schede della configurazione
    def _build_pages(self) -> None:
        s, f = self.settings, self.fonts

        self.entries: dict[str, ctk.CTkEntry] = {}

        def card(tab, title, row, col, span=1):
            c = Card(self.pages[tab], title, f)
            c.grid(row=row, column=col, columnspan=span, sticky="nsew",
                   padx=(0, theme.GAP if col == 0 and span == 1 else 4), pady=(0, theme.GAP))
            c.body.grid_columnconfigure(1, weight=1)
            c._r = 0
            return c

        def note(c, text):
            lab = ctk.CTkLabel(c.body, text=text, font=f.small, text_color=theme.TEXT_DIM, justify="left",
                               anchor="w", wraplength=380)
            lab.grid(row=c._r, column=0, columnspan=3, sticky="ew", pady=(0, 8))
            c._r += 1

            # il testo va a capo sulla larghezza reale del riquadro; la soglia evita ridisegni a catena
            def fit(e, w=lab):
                wl = max(120, int((e.width - 8) / theme.scaling(w)))
                if w.winfo_exists() and abs(int(w.cget("wraplength")) - wl) > 2:
                    w.configure(wraplength=wl)
            c.body.bind("<Configure>", fit, add="+")
            return lab

        def field(c, key, label, placeholder="", mono=False, browse=None):
            req = key in dict(REQUIRED_FIELDS)
            cap = caption(c.body, label + (" *" if req else ""), f)
            cap.grid(row=c._r, column=0, sticky="w", padx=(0, 10), pady=4)
            if req:
                cap.configure(text_color=theme.ACCENT)
            e = ctk.CTkEntry(c.body, height=30, font=f.mono if mono else f.body, placeholder_text=placeholder)
            if getattr(s, key):
                e.insert(0, str(getattr(s, key)))
            e.grid(row=c._r, column=1, sticky="ew", pady=4)
            self.vars[key] = EntryVar(e)
            self.entries[key] = e
            if browse:
                button(c.body, tr("Sfoglia…"), browse, width=84).grid(row=c._r, column=2, padx=(theme.GAP, 0))
            e.bind("<KeyRelease>", lambda _e: self._summary_later(), add="+")
            if req:                                      # il bordo rosso del campo mancante si spegne scrivendo
                e.bind("<KeyRelease>", lambda _e, e=e: e.configure(border_color=theme.BORDER, border_width=1)
                       if e.get().strip() else None, add="+")
            c._r += 1
            return e

        def switch(c, key, text, soon=False):
            var = tk.BooleanVar(value=bool(getattr(s, key)) and not soon)
            self.vars[key] = var
            w = ctk.CTkSwitch(c.body, text=text + (tr(SOON) if soon else ""), variable=var, font=f.body,
                              command=self._summary_later)
            if soon:
                w.configure(state="disabled")
            w.grid(row=c._r, column=0, columnspan=3, sticky="w", pady=4)
            c._r += 1
            return w

        def choice(c, key, label, values):
            caption(c.body, tr(label), f).grid(row=c._r, column=0, sticky="w", padx=(0, 10), pady=4)
            var = tk.StringVar(value=tr(getattr(s, key) if getattr(s, key) in values else values[0]))
            self.vars[key] = ChoiceVar(var, values)
            # scelta a segmenti: il menu a tendina di CustomTkinter dentro un'area scorrevole entra in un ciclo di ridisegno
            m = ctk.CTkSegmentedButton(c.body, variable=var, values=[tr(v) for v in values], height=30, font=f.body,
                                       fg_color=theme.INPUT, selected_color=theme.ACCENT_DIM,
                                       selected_hover_color=theme.BTN_HOVER, unselected_color=theme.INPUT,
                                       unselected_hover_color=theme.HOVER, text_color=theme.TEXT,
                                       corner_radius=4, command=lambda _v: self._summary_later())
            m.grid(row=c._r, column=1, sticky="w", pady=4)
            c._r += 1
            return m

        # ---- Generale
        c = card("general", tr("Intestazione dei report"), 0, 0, span=2)
        note(c, tr("Il logo e le tre righe di intestazione dell'azienda, dell'ente o del reparto dell'operatore. "
                "Compaiono grandi sulla copertina dei report PDF e in piccolo nella testata di ogni pagina. Il "
                "logo viene copiato nella cartella 'branding' del programma; la sua impronta è annotata nel report."))
        field(c, "org_logo", tr("Logo"), tr("PNG o JPG, sfondo trasparente consigliato"), mono=True, browse=self._pick_logo)
        self.logo_preview = ctk.CTkLabel(c.body, text="", height=10)
        self.logo_preview.grid(row=c._r, column=1, sticky="w", pady=(2, 8))
        c._r += 1
        field(c, "org_line1", tr("Riga 1"), tr("es. Polizia di Stato"))
        field(c, "org_line2", tr("Riga 2"), tr("es. Compartimento Polizia Postale e delle Comunicazioni"))
        field(c, "org_line3", tr("Riga 3"), tr("es. Sezione di Verona"))
        button(c.body, tr("Rimuovi il logo"), self._clear_logo, width=140).grid(row=c._r, column=1, sticky="w", pady=(6, 0))
        c._r += 1
        self.after(200, self._logo_preview)
        c = card("general", tr("I casi"), 1, 0, span=2)
        note(c, tr("Ogni caso resta aperto finché non lo chiudi dalla scheda Casi: da lì apri un nuovo caso, riprendi un caso aperto per aggiungere sessioni o consulti in "
                "sola lettura sessioni, istantanee, sorgenti e video. Alla chiusura il caso viene sigillato: report "
                "PDF finali nella sua cartella reports, impronta di ogni file in seal.json, sigillo nel registro di "
                "audit e file di sola lettura."))
        c = card("general", tr("Lingua") + ("" if language() == "en" else " · Language"), 2, 0, span=2)
        note(c, tr("Lingua dell'interfaccia e dei report PDF. Il cambio vale subito; i report già creati restano "
                   "nella lingua in cui sono stati generati."))
        self.lang_menu = ctk.CTkSegmentedButton(c.body, values=list(LANGUAGES.values()), height=30, font=f.body,
                                                fg_color=theme.INPUT, selected_color=theme.ACCENT_DIM,
                                                selected_hover_color=theme.BTN_HOVER, unselected_color=theme.INPUT,
                                                unselected_hover_color=theme.HOVER, text_color=theme.TEXT,
                                                corner_radius=4, command=self._set_language)
        self.lang_menu.set(LANGUAGES[language()])
        self.lang_menu.grid(row=c._r, column=0, columnspan=3, sticky="w", pady=4)
        c._r += 1
        button(c.body, tr("Disclaimer"), lambda: welcome.show_terms(self), width=140).grid(
            row=c._r, column=0, columnspan=3, sticky="w", pady=(6, 0))
        c._r += 1

        # ---- Sessione: il browser forense parte da qui, sul caso corrente
        c = card("case", tr("Sessione"), 0, 0, span=2)
        note(c, tr("Apre Firefox con un profilo isolato in una finestra a parte e annota ogni operazione nel registro "
                "di audit del caso corrente (da creare o aprire nella scheda Casi). Prima chiede luogo, presenti e "
                "indirizzo da aprire. Chiudendo, la sessione viene sigillata con gli hash."))
        row = ctk.CTkFrame(c.body, fg_color="transparent")
        row.grid(row=c._r, column=0, columnspan=3, sticky="w")
        self.btn_start = button(row, tr("▶  Avvia nuova sessione nel browser"), self._toggle_session, primary=True, height=38,
                                width=320)
        self.btn_start.pack(side="left")
        self.btn_report = button(row, tr("⎙  Report PDF del caso"), self.make_report, height=38, width=220)
        self.btn_report.pack(side="left", padx=(theme.GAP, 0))
        c._r += 1

        # ---- Fascicolo
        c = card("case", tr("Il caso"), 1, 0)
        note(c, tr("Questi dati identificano il caso: danno il nome alla sua cartella e sono ripetuti nel "
                "registro di audit a ogni sessione. * = obbligatorio. Dopo la prima sessione non si modificano più."))
        field(c, "case_number", tr("Numero"), "es. 1234/2026 R.G.N.R.")
        field(c, "case_title", tr("Oggetto"), tr("di che cosa si tratta"))
        field(c, "authority", tr("Disposto da"), tr("autorità giudiziaria o committente"))
        field(c, "assignment", tr("Incarico"), tr("atto e data, es. delega del 3.12.2026"))
        field(c, "party", tr("Parti"), tr("soggetti interessati"))
        field(c, "case_notes", tr("Note"), tr("quesito, riferimenti"))
        self.case_lock_label = ctk.CTkLabel(c.body, text="", font=f.small, text_color=theme.WARN, anchor="w",
                                            justify="left", wraplength=380)
        self.case_lock_label.grid(row=c._r, column=0, columnspan=3, sticky="ew", pady=(6, 0))
        c._r += 1
        c = card("case", tr("Chi opera"), 1, 1)
        note(c, tr("Chi siede davanti al browser. Ogni riga del registro di audit porta il suo nome, insieme al "
                "nome del PC e all'utente di Windows. * = obbligatorio."))
        field(c, "operator_name", tr("Operatore"), tr("nome e cognome"))
        field(c, "operator_role", tr("Qualifica"), tr("es. consulente tecnico, ufficiale di p.g."))
        field(c, "operator_id", tr("Matricola"), tr("matricola, tessera o iscrizione all'albo"))
        field(c, "agency", tr("Ente / studio"))
        field(c, "operator_contact", tr("Recapito"), tr("email o telefono"))
        c = card("case", tr("Nuovo caso"), 2, 0, span=2)
        note(c, tr("Per un nuovo caso premi «Nuovo caso» nella scheda Casi: questi campi si svuotano. Compilali e premi "
                "«Crea il caso», oppure direttamente «Avvia nuova sessione nel browser»: il caso nasce con i dati "
                "indicati e diventa il caso corrente."))
        self.btn_create_case = button(c.body, tr("＋  Crea il caso con questi dati"), self.create_case, primary=True,
                                      width=260)
        self.btn_create_case.grid(row=c._r, column=0, columnspan=3, sticky="w")
        c._r += 1

        # ---- Destinazione
        c = card("output", tr("Dove finiscono le prove"), 0, 0, span=2)
        note(c, tr("Ogni caso ha la sua cartella con il registro di audit (audit.jsonl); dentro, ogni sessione "
                "ha una cartella con data e ora, mai riusata: istantanee, sorgenti, registro di rete e "
                "manifest con gli hash. Vuoto = cartella 'cases' accanto al programma."))
        field(c, "output_dir", tr("Cartella"), DEFAULT_CASES_DIR, mono=True, browse=self._pick_output)

        # ---- Percorso di rete
        c = card("net", tr("Da dove esci"), 0, 0)
        note(c, tr("Il browser forense esce in rete direttamente oppure da un proxy. 'Tor' usa il servizio Tor "
                "già avviato sul PC (SOCKS5 su 127.0.0.1:9050 se non indichi altro) oppure, se non c'è, avvia il "
                "Tor scaricato nella scheda Componenti e lo ferma a fine sessione. Il proxy vale solo per "
                "il browser forense, non per il resto del PC."))
        choice(c, "proxy_mode", "Uscita", PROXY_MODES)
        field(c, "proxy_host", tr("Host"), "es. 127.0.0.1", mono=True)
        field(c, "proxy_port", tr("Porta"), "es. 8080 · 1080 · 9050", mono=True)
        switch(c, "proxy_remote_dns", tr("SOCKS5: i nomi li risolve il proxy (nessuna fuga DNS)"))
        field(c, "vpn_note", tr("VPN in uso"), tr("annotata nel registro, es. Mullvad · Stoccolma"))
        note(c, tr("Server DNS: 'sistema' usa quello del PC (di solito il router). Un server pubblico vale per il "
                "rilievo DNS del sito e per la copia dei pacchetti (le richieste DNS restano in chiaro nella "
                "cattura); senza copia dei pacchetti il browser usa il DNS-over-HTTPS dello stesso fornitore. "
                "Con un proxy che risolve i nomi decide il proxy. Il server usato finisce nel registro di audit."))
        choice(c, "dns_mode", "DNS", dnsconf.DNS_MODES)
        field(c, "dns_custom", tr("DNS personalizzato"), "es. 208.67.222.222, 208.67.220.220", mono=True)
        c = card("net", tr("Fotografia della rete"), 0, 1)
        note(c, tr("Prima di navigare WebSnex fissa nella cartella del caso com'era la rete in quel momento. L'IP pubblico "
                "è quello visto dal browser stesso, quindi dietro lo stesso proxy o VPN. DNS e traceroute "
                "partono dal PC: con un proxy attivo vengono saltati per non scoprire l'IP reale."))
        switch(c, "record_public_ip", tr("IP pubblico di uscita"))
        field(c, "ip_check_url", tr("Servizio IP"), mono=True)
        switch(c, "pre_dns", tr("Indirizzi IP del sito (DNS)"))
        switch(c, "pre_whois", tr("Intestatario del dominio (whois)"))
        switch(c, "pre_trace", tr("Strada fino al sito (traceroute)"))
        c = card("net", tr("Traffico grezzo"), 1, 0, span=2)
        note(c, tr("Oltre al registro HTTP, la copia dei pacchetti (pcapng) del solo browser forense: il traffico "
                "degli altri programmi del PC non entra mai nel file. Il browser esce da un relay locale di "
                "WebSnex che usa porte riservate, senza aprire né toccare il traffico; pktmon, lo strumento di "
                "cattura incluso in Windows, registra la scheda di rete di uscita e alla chiusura restano solo le "
                "connessioni del browser, richieste DNS comprese. pktmon chiede i diritti di amministratore: "
                "all'avvio della sessione Windows chiede la conferma. Con le chiavi TLS il traffico cifrato della "
                "sessione si può rileggere in chiaro con Wireshark."))
        switch(c, "pcap", tr("Copia dei pacchetti del browser forense in formato pcapng"))
        switch(c, "tls_keys", tr("Salva anche le chiavi TLS della sessione"))
        self.pcap_label = ctk.CTkLabel(c.body, text="", font=f.mono, text_color=theme.TEXT_SOFT, anchor="w")
        self.pcap_label.grid(row=c._r, column=0, columnspan=3, sticky="ew", pady=(6, 0))

        # ---- Prove
        c = card("evidence", tr("Che cosa si può fissare"), 0, 0)
        note(c, tr("I tipi di prova disponibili nella finestra della sessione. Ogni file viene sigillato con "
                "l'hash nel momento in cui nasce."))
        switch(c, "shot_visible", tr("Istantanea dell'area visibile (PNG)"))
        switch(c, "shot_full_page", tr("Istantanea della pagina intera (PNG)"))
        switch(c, "save_html", tr("Sorgente della pagina così com'è nel browser (DOM)"))
        switch(c, "shot_on_load", tr("Un'istantanea da sola a ogni pagina caricata"))
        c = card("evidence", tr("Registrazione continua"), 0, 1)
        note(c, tr("Quello che viene registrato da solo per tutta la sessione, senza che l'operatore faccia nulla. "
                "L'archivio HAR nasce alla chiusura dal registro HTTP, con i contenuti delle risposte. Il filmato "
                "riprende solo la finestra del browser forense, anche se coperta da altre finestre."))
        switch(c, "html_on_load", tr("Sorgente e impronta di ogni pagina caricata"))
        switch(c, "hash_downloads", tr("File scaricati nella cartella della sessione, con impronta"))
        switch(c, "network_log", tr("Registro HTTP: ogni richiesta e risposta, con intestazioni e orari"))
        switch(c, "har_export", tr("Archivio HAR 1.2, con i contenuti delle risposte"))
        switch(c, "video", tr("Filmato della sessione (finestra del browser)"))
        field(c, "video_fps", tr("Fotogrammi/s"), tr("da 1 a 30 · consigliati 10-15"), mono=True)

        # ---- Sigilli
        c = card("seal", tr("Impronte dei file"), 0, 0)
        note(c, tr("SHA-256 è sempre calcolato su ogni prova. MD5 e SHA-1 si possono aggiungere per i "
                "laboratori che li chiedono ancora: da soli non bastano più."))
        on = ctk.CTkSwitch(c.body, text=tr("SHA-256  · sempre attivo"), font=f.body)
        on.select()
        on.configure(state="disabled")
        on.grid(row=c._r, column=0, columnspan=3, sticky="w", pady=4)
        c._r += 1
        switch(c, "hash_sha1", tr("Aggiungi SHA-1"))
        switch(c, "hash_md5", tr("Aggiungi MD5"))
        c = card("seal", tr("Registro di audit e manifest"), 0, 1)
        note(c, tr("Il registro di audit del caso annota ogni operazione, con ora, sessione e operatore. Ogni "
                "riga porta l'impronta della precedente: togliere o cambiare una riga rompe la catena. Il "
                "manifest elenca ogni file della sessione con la sua impronta. 'Controlla un registro…' nel "
                "menu ricalcola la catena."))
        switch(c, "hash_chain", tr("Registro di audit a catena di hash"))
        switch(c, "write_manifest", tr("Manifest con le impronte alla chiusura (manifest.json + .sha256)"))

        # ---- Tempo e firma
        c = card("time", tr("Ora certa"), 0, 0)
        note(c, tr("All'apertura di ogni acquisizione l'orologio del PC viene confrontato con un server NTP e lo "
                "scarto finisce nel registro. Gli orari sono sempre scritti in UTC e in ora locale."))
        switch(c, "ntp_check", tr("Confronta l'ora del PC con NTP"))
        field(c, "ntp_server", tr("Server NTP"), "pool.ntp.org", mono=True)
        self.ntp_label = ctk.CTkLabel(c.body, text="", font=f.mono, text_color=theme.OK, anchor="w")
        self.ntp_label.grid(row=c._r, column=0, columnspan=3, sticky="ew", pady=(6, 0))
        c = card("time", tr("Marca temporale e firma"), 0, 1)
        note(c, tr("Una marca temporale RFC 3161 sul manifest prova che la sessione esisteva a quell'ora; la "
                "firma con il certificato dell'operatore dice chi lo ha chiuso. Alla chiusura della sessione "
                "nascono manifest.json.tsr (risposta della TSA) e manifest.json.p7s (firma CMS staccata): "
                "entrambi vengono verificati subito e annotati nel registro di audit. La richiesta alla TSA parte "
                "dal PC, non dal proxy del browser, e invia solo l'impronta del manifest. La password del "
                "certificato si chiede a ogni sessione e non viene salvata. Se la TSA principale non risponde "
                "si riprova e poi si passa a quelle di riserva; se nessuna risponde, la marca si può chiedere più "
                "tardi dalla scheda Casi («Marca temporale mancante») e viene ritentata alla chiusura del caso."))
        switch(c, "tsa_enabled", tr("Marca temporale RFC 3161 sul manifest"))
        field(c, "tsa_url", tr("Servizio TSA"), "https://freetsa.org/tsr", mono=True)
        field(c, "tsa_fallback", tr("TSA di riserva"), tr("indirizzi separati da spazi"), mono=True)
        switch(c, "sign_enabled", tr("Firma del manifest (CMS / PKCS#7 staccata)"))
        field(c, "sign_cert", tr("Certificato"), ".p12 / .pfx", mono=True, browse=self._pick_cert)
        row = ctk.CTkFrame(c.body, fg_color="transparent")
        row.grid(row=c._r, column=0, columnspan=3, sticky="w", pady=(6, 0))
        button(row, tr("Prova la TSA"), self._test_tsa, width=130).pack(side="left")
        button(row, tr("Prova il certificato…"), self._test_cert, width=170).pack(side="left", padx=(theme.GAP, 0))
        c._r += 1
        self.pki_label = ctk.CTkLabel(c.body, text="", font=f.small, text_color=theme.TEXT_SOFT, anchor="w",
                                      justify="left", wraplength=380)
        self.pki_label.grid(row=c._r, column=0, columnspan=3, sticky="ew", pady=(6, 0))
        c._r += 1
        ok, why = pki.available()
        if not ok:
            self.pki_label.configure(text=why, text_color=theme.WARN)

        # ---- Browser
        c = card("browser", tr("Motore Gecko"), 0, 0)
        note(c, tr("Il browser forense è Firefox, guidato con WebDriver BiDi. Vuoto = il Firefox ESR portable "
                "scaricato nella scheda Componenti; se manca, quello installato sul PC."))
        field(c, "firefox_path", "firefox.exe", tr("rilevamento automatico"), mono=True, browse=self._pick_firefox)
        self.ff_label = ctk.CTkLabel(c.body, text="", font=f.mono, text_color=theme.OK, anchor="w")
        self.ff_label.grid(row=c._r, column=0, columnspan=3, sticky="ew", pady=(6, 0))
        c = card("browser", tr("Profilo isolato"), 0, 1)
        note(c, tr("Il browser forense non tocca mai il tuo Firefox: parte con un profilo vuoto, senza "
                "cronologia, cookie, estensioni, telemetria o aggiornamenti. Di norma il profilo viene "
                "eliminato alla chiusura; conservalo se servono cookie e cache della sessione."))
        choice(c, "profile_mode", tr("Profilo"), PROFILE_MODES)
        switch(c, "disable_cache", tr("Niente cache su disco"))
        field(c, "accept_language", tr("Lingue"), "it-IT, it, en-US, en", mono=True)
        field(c, "window_width", tr("Larghezza"), "1366", mono=True)
        field(c, "window_height", tr("Altezza"), "900", mono=True)

        # ---- Componenti
        c = card("tools", tr("Firefox ESR portable"), 0, 0, span=2)
        note(c, tr("Il motore del browser forense. Viene scaricato dal sito di Mozilla nella cartella 'tools' del "
                "programma, confrontato con l'impronta SHA-512 pubblicata da Mozilla ed estratto senza "
                "installare nulla sul PC. Resta fermo alla versione scaricata (niente aggiornamenti "
                "automatici): versione, origine e impronta finiscono nel registro di audit."))
        self.tool_label = ctk.CTkLabel(c.body, text="", font=f.mono, text_color=theme.TEXT_SOFT, anchor="w",
                                       justify="left")
        self.tool_label.grid(row=c._r, column=0, columnspan=3, sticky="ew")
        self.tool_bar = ctk.CTkProgressBar(c.body, height=4)
        self.tool_bar.set(0)
        self.tool_bar.grid(row=c._r + 1, column=0, columnspan=3, sticky="ew", pady=(8, 10))
        row = ctk.CTkFrame(c.body, fg_color="transparent")
        row.grid(row=c._r + 2, column=0, columnspan=3, sticky="w")
        self.btn_tool = button(row, tr("Scarica / aggiorna"), self._download_firefox, primary=True, width=150)
        self.btn_tool.pack(side="left")
        button(row, tr("Rimuovi"), self._remove_firefox, danger=True, width=110).pack(side="left", padx=(theme.GAP, 0))
        button(row, tr("Apri cartella tools"), lambda: self.open_dir(TOOLS_DIR), width=150).pack(
            side="left", padx=(theme.GAP, 0))
        c = card("tools", tr("pktmon · cattura dei pacchetti"), 1, 0)
        note(c, tr("La copia dei pacchetti la fa pktmon (Packet Monitor), incluso in Windows 10 (dalla versione "
                "2004) e in Windows 11: nessun driver o programma di terze parti da installare. Chiede i diritti "
                "di amministratore a ogni sessione con cattura: Windows mostra la richiesta di conferma, il "
                "browser resta un normale programma utente."))
        self.pk_label = ctk.CTkLabel(c.body, text="", font=f.mono, text_color=theme.TEXT_SOFT, anchor="w",
                                     justify="left", wraplength=420)
        self.pk_label.grid(row=c._r, column=0, columnspan=3, sticky="ew")
        c = card("tools", tr("Wireshark · facoltativo"), 1, 1)
        note(c, tr("Non serve per catturare: serve per rileggere le catture pcapng (anche in chiaro, con le chiavi "
                "TLS). Il pacchetto ufficiale viene scaricato, confrontato con l'impronta SHA-256 pubblicata da "
                "Wireshark ed estratto in 'tools' senza installarlo. In alternativa va bene il Wireshark "
                "installato sul PC."))
        self.ws_label = ctk.CTkLabel(c.body, text="", font=f.mono, text_color=theme.TEXT_SOFT, anchor="w",
                                     justify="left")
        self.ws_label.grid(row=c._r, column=0, columnspan=3, sticky="ew")
        self.ws_bar = ctk.CTkProgressBar(c.body, height=4)
        self.ws_bar.set(0)
        self.ws_bar.grid(row=c._r + 1, column=0, columnspan=3, sticky="ew", pady=(8, 10))
        row = ctk.CTkFrame(c.body, fg_color="transparent")
        row.grid(row=c._r + 2, column=0, columnspan=3, sticky="w")
        self.btn_ws = button(row, tr("Scarica / aggiorna"), self._download_wireshark, primary=True, width=150)
        self.btn_ws.pack(side="left")
        button(row, tr("Rimuovi"), self._remove_wireshark, danger=True, width=110).pack(side="left", padx=(theme.GAP, 0))
        c = card("tools", tr("Tor · Expert Bundle"), 2, 0, span=2)
        note(c, tr("Serve per l'uscita 'Tor' della scheda Rete, se sul PC Tor non è già attivo. Il Tor Expert "
                "Bundle ufficiale (solo il programma tor, senza browser) viene scaricato da dist.torproject.org, "
                "confrontato con l'impronta SHA-256 pubblicata dal Tor Project ed estratto in 'tools/tor'; la "
                "firma GPG resta accanto per una verifica indipendente. All'avvio della sessione WebSnex lo avvia "
                "con una porta privata, aspetta il collegamento alla rete Tor, verifica l'uscita con "
                "check.torproject.org e alla fine lo ferma."))
        self.tor_label = ctk.CTkLabel(c.body, text="", font=f.mono, text_color=theme.TEXT_SOFT, anchor="w",
                                      justify="left")
        self.tor_label.grid(row=c._r, column=0, columnspan=3, sticky="ew")
        self.tor_bar = ctk.CTkProgressBar(c.body, height=4)
        self.tor_bar.set(0)
        self.tor_bar.grid(row=c._r + 1, column=0, columnspan=3, sticky="ew", pady=(8, 10))
        row = ctk.CTkFrame(c.body, fg_color="transparent")
        row.grid(row=c._r + 2, column=0, columnspan=3, sticky="w")
        self.btn_tor = button(row, tr("Scarica / aggiorna"), self._download_tor, primary=True, width=150)
        self.btn_tor.pack(side="left")
        button(row, tr("Rimuovi"), self._remove_tor, danger=True, width=110).pack(side="left", padx=(theme.GAP, 0))
        c = card("tools", tr("Tutto in una cartella"), 3, 0, span=2)
        note(c, tr("WebSnex non installa nulla nel sistema: configurazione, componenti, file temporanei e casi "
                "stanno nella cartella del programma, che si può copiare su un altro PC o su una chiavetta. "
                "Il filmato della sessione e l'archivio HAR non hanno bisogno di componenti aggiuntivi."))

    def _build_footer(self) -> None:
        footer = ctk.CTkFrame(self, fg_color=theme.BG, corner_radius=0, height=26)
        footer.grid(row=4, column=0, sticky="ew")
        footer.grid_propagate(False)
        footer.grid_columnconfigure(0, weight=1)
        footer.grid_rowconfigure(0, weight=1)
        self.status_label = ctk.CTkLabel(footer, text=tr("Pronto."), font=self.fonts.small,
                                         text_color=theme.TEXT_SOFT, anchor="w")
        self.status_label.grid(row=0, column=0, sticky="ew", padx=(16, 8))
        import platform

        ctk.CTkLabel(footer, text=f"{platform.system()} {platform.release()} ({platform.version()})",
                     font=self.fonts.tiny, text_color=theme.TEXT_DIM).grid(row=0, column=2, sticky="e", padx=(0, 16))
        ctk.CTkLabel(footer, text=CREDITS, font=self.fonts.tiny,
                     text_color=theme.TEXT_DIM).grid(row=0, column=4, sticky="e", padx=(0, 16))

    # ================================================================ helper
    def _show_tab(self, key: str) -> None:
        """Mostra una pagina: Casi e Caso corrente dal menu di sinistra, le altre sono schede di Configurazione."""
        nav = key if key in ("cases", "case") else "config"
        for k, page in self.pages.items():
            if k == key:
                page.grid(row=1, column=0, sticky="nsew", pady=(0 if nav != "config" else theme.GAP, 0))
                if key == "cases" and getattr(self, "case_manager", None):
                    self.case_manager.refresh()
            else:
                page.grid_remove()
        if nav == "config":
            self._config_tab = key
            self.tabbar.grid()
            self.tabbar.select(key)
        else:
            self.tabbar.grid_remove()
        if nav == "cases":
            self.stats.grid_remove()
        else:
            self.stats.grid()
        caption_text, title = PAGE_TITLES[nav]
        self.head_caption.configure(text=tr(caption_text))
        self.head_title.configure(text=tr(title))
        for k, b in self.nav.items():
            on = k == nav
            b.configure(fg_color=theme.ACCENT_BG if on else "transparent",
                        text_color=theme.TEXT if on else theme.TEXT_SOFT)

    def open_manual(self) -> None:
        from .manual import open_manual
        open_manual(self)

    def say(self, text: str, kind: str = "") -> None:
        color = {"err": theme.ERR, "warn": theme.WARN, "ok": theme.OK}.get(kind, theme.TEXT_SOFT)
        self.status_label.configure(text=text, text_color=color)

    def _hint(self, text: str) -> None:
        if text:
            self.hint_label.configure(text=text)
            self.hint_label.grid()
        else:
            self.hint_label.grid_remove()

    def _status(self, key: str, text: str, color: str = theme.TEXT_FAINT) -> None:
        dot, val = self.status_rows[key]
        dot.configure(text_color=color)
        val.configure(text=text)

    def _pump(self) -> None:
        """Messaggi dai thread di lavoro (acquisizione, verifiche)."""
        try:
            while True:
                kind, payload = self.ui_queue.get_nowait()
                if kind == "call":
                    payload()
                elif kind == "log":
                    line, tag = payload
                    if self.session and self.session.winfo_exists():
                        self.session.write(line, tag)
                    self.say(line.split("  ", 1)[-1], tag)
                elif kind == "stats":
                    if self.session and self.session.winfo_exists():
                        self.session.set_stats(payload)
                elif kind == "state":
                    self._session_state(payload)
        except queue.Empty:
            pass
        self.after(100, self._pump)

    def ui(self, fn) -> None:
        self.ui_queue.put(("call", fn))

    def run_bg(self, fn) -> None:
        """Operazione lenta fuori dal thread dell'interfaccia; l'errore finisce nel registro a schermo."""
        def wrap():
            try:
                fn()
            except Exception as e:  # noqa: BLE001
                self.ui_queue.put(("log", (time.strftime("%H:%M:%S") + tr("  errore: {e}", e=e), "err")))
        threading.Thread(target=wrap, daemon=True).start()

    def _tk_exception(self, exc, val, tb) -> None:
        traceback.print_exception(exc, val, tb)
        self.say(tr("errore: {val}", val=val), "err")

    def open_dir(self, path: str) -> None:
        if not path:
            return
        os.makedirs(path, exist_ok=True)
        if sys.platform == "win32":
            os.startfile(path)  # noqa: S606
        else:
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", path])

    # ================================================================ configurazione
    def _collect(self) -> None:
        for key, var in self.vars.items():
            value = var.get()
            setattr(self.settings, key, value.strip() if isinstance(value, str) else bool(value))

    def _save(self, quiet: bool = False) -> bool:
        self._collect()
        ok = self.settings.save(CONFIG_FILE)
        if not quiet or not ok:
            self.say(tr("Configurazione salvata.") if ok else tr("Non riesco a scrivere {CONFIG_FILE}", CONFIG_FILE=CONFIG_FILE),
                     "ok" if ok else "err")
        return ok

    def _cases_dir(self) -> str:
        return self.vars["output_dir"].get().strip() or DEFAULT_CASES_DIR

    def _pick_output(self) -> None:
        d = filedialog.askdirectory(parent=self, title=tr("Cartella dei casi"), initialdir=self._cases_dir())
        if d:
            self.vars["output_dir"].set(os.path.normpath(d))

    def _pick_logo(self) -> None:
        p = filedialog.askopenfilename(parent=self, title=tr("Logo dell'ente"),
                                       filetypes=[("Immagini", "*.png *.jpg *.jpeg *.gif *.bmp *.webp"),
                                                  (tr("Tutti i file"), "*.*")])
        if not p:
            return
        try:
            from PIL import Image

            with Image.open(p) as im:
                im.verify()
            os.makedirs(BRANDING_DIR, exist_ok=True)
            dest = os.path.join(BRANDING_DIR, "logo" + os.path.splitext(p)[1].lower())
            if os.path.normcase(os.path.abspath(p)) != os.path.normcase(os.path.abspath(dest)):
                shutil.copyfile(p, dest)
        except Exception as e:  # noqa: BLE001
            self.say(tr("Logo non utilizzabile: {e}", e=e), "err")
            return
        self.vars["org_logo"].set(dest)
        self._save(quiet=True)
        self._logo_preview()
        self.say(tr("Logo copiato in {dest}.", dest=dest), "ok")

    def _clear_logo(self) -> None:
        self.vars["org_logo"].set("")
        self._save(quiet=True)
        self._logo_preview()

    def _logo_preview(self) -> None:
        path = self.vars["org_logo"].get().strip()
        img = None
        if path and os.path.isfile(path):
            try:
                from PIL import Image

                with Image.open(path) as im:
                    im = im.convert("RGBA")
                    im.thumbnail((220, 70))
                    img = ctk.CTkImage(light_image=im, dark_image=im, size=im.size)
            except Exception:  # noqa: BLE001
                img = None
        self._logo_img = img
        if img is not None:
            self.logo_preview.configure(image=img, text="")
        else:
            self.logo_preview.configure(image=None, text=tr("nessun logo") if not path else tr("logo non leggibile"),
                                        font=self.fonts.small, text_color=theme.TEXT_DIM if not path else theme.ERR)

    # ---------------------------------------------------------------- casi
    def open_cases(self) -> None:
        self._show_tab("cases")

    def new_case(self) -> None:
        """Nuovo caso: tutti i campi della scheda Caso corrente vuoti, da riempire con i dati del nuovo caso."""
        self._pulse_start(False)
        for key in CASE_FIELDS:
            if key in self.vars:
                self.vars[key].set("")
        for key in SESSION_FIELDS:                       # luogo, presenti, indirizzo: si chiedono alla sessione
            setattr(self.settings, key, "")
        self._apply_case_lock(False)
        self._refresh_summary()
        self._show_tab("case")
        self._hint(tr("Nuovo caso: compila i campi e premi «Crea il caso con questi dati» in fondo alla scheda."))
        self.say(tr("Nuovo caso: i campi della scheda Caso corrente sono vuoti."), "ok")

    def create_case(self) -> None:
        if self.acq and self.acq.running:
            self.say(tr("C'è una sessione di acquisizione in corso: chiudila prima di creare un nuovo caso."), "err")
            return
        self._collect()
        s = Settings(**self.settings.as_dict())
        err = self.case_manager.create(s)
        if err:
            self.say(err, "err")
            return
        self._save(quiet=True)
        self._hint("")
        self._apply_case_lock()
        self._show_tab("case")                           # si resta sul caso: il prossimo passo è la sessione
        self._pulse_start(True)

    def use_case(self, case: dict, number: str = "", last: dict | None = None) -> None:
        """Il caso aperto dalla scheda Casi diventa quello delle prossime sessioni: tutti i suoi dati nella
        scheda Caso."""
        for key in CASE_FIELDS:
            if key in self.vars:
                self.vars[key].set(str(case.get(key, "") or ""))
        if last is not None:                             # luogo, presenti, indirizzo dell'ultima sessione:
            for key in SESSION_FIELDS:                   # proposti nella finestra «Nuova sessione»
                setattr(self.settings, key, str(last.get(key, "") or ""))
        self._hint("")
        if number and not str(case.get("case_number") or "").strip():
            self.vars["case_number"].set(number)
        self._save(quiet=True)
        self._apply_case_lock()
        self._refresh_summary()
        self._show_tab("case")
        self.say(tr("Caso {x} pronto: «Avvia nuova sessione nel browser» aggiunge una nuova sessione.", x=self.vars['case_number'].get()),
                 "ok")

    def _apply_case_lock(self, check: bool = True) -> bool:
        """Dati del caso in sola lettura se il caso corrente ha gia' avuto una sessione."""
        locked = False
        number = self.vars["case_number"].get().strip() if "case_number" in self.vars else ""
        if check and number:
            root = os.path.join(os.path.normpath(self._cases_dir()), _safe(number))
            try:
                with open(os.path.join(root, cases.AUDIT_FILE), encoding="utf-8") as fh:
                    locked = '"sessione_aperta"' in fh.read()
            except OSError:
                locked = False
        for key in LOCKED_FIELDS:
            e = self.entries.get(key)
            if e is not None:
                e.configure(state="disabled" if locked else "normal",
                            text_color=theme.TEXT_SOFT if locked else theme.TEXT)
        if getattr(self, "case_lock_label", None) is not None:
            self.case_lock_label.configure(
                text=tr("🔒 Il caso ha già sessioni: i suoi dati non si modificano più. Per un altro caso premi "
                     "«Nuovo caso» nella scheda Casi.") if locked else "")
        if getattr(self, "btn_create_case", None) is not None:
            self.btn_create_case.configure(state="disabled" if locked else "normal")
        return locked

    def _mark_missing(self, missing: list[str]) -> None:
        for key, _label in REQUIRED_FIELDS:
            e = self.entries.get(key)
            if e is not None:
                e.configure(border_color=theme.ERR if key in missing else theme.BORDER,
                            border_width=2 if key in missing else 1)

    def _case_root(self, s: Settings) -> str:
        return os.path.join(os.path.normpath(s.output_dir or DEFAULT_CASES_DIR), _safe(s.case_number))

    def _pick_firefox(self) -> None:
        p = filedialog.askopenfilename(parent=self, title="firefox.exe",
                                       filetypes=[("Firefox", "firefox.exe firefox"), (tr("Tutti i file"), "*.*")])
        if p:
            self.vars["firefox_path"].set(os.path.normpath(p))
            self._detect_firefox()

    def _summary_later(self) -> None:
        if self._summary_job:
            self.after_cancel(self._summary_job)
        self._summary_job = self.after(250, self._refresh_summary)

    def _refresh_summary(self) -> None:
        self._summary_job = None
        v = {k: var.get() for k, var in self.vars.items()}
        case = str(v["case_number"]).strip()
        oper = str(v["operator_name"]).strip()
        self.case_chip.configure(text=case or "—")
        self.c_case.set(case or tr("da indicare"))
        self.c_case.value.configure(text_color=theme.TEXT if case else theme.WARN)
        self.c_operator.set(oper or tr("da indicare"))
        self.c_operator.value.configure(text_color=theme.TEXT if oper else theme.WARN)
        mode = v["proxy_mode"]
        if mode == "nessuno":
            net, color = tr("diretta"), theme.TEXT
        else:
            host = str(v["proxy_host"]).strip() or ("127.0.0.1" if mode == "Tor" else "")
            port = str(v["proxy_port"]).strip() or ("9050" if mode == "Tor" else "")
            good = bool(host) and port.isdigit()
            net, color = (f"{mode} {host}:{port}" if good else tr("{mode}: manca host/porta", mode=mode)), (
                theme.ACCENT if good else theme.ERR)
        self.c_net.set(net)
        self.c_net.value.configure(text_color=color)
        self._status("RETE", net, theme.OK if color != theme.ERR else theme.ERR)
        self.c_time.set(self.ntp_text)
        out = self._cases_dir()
        ok = writable(out) if os.path.isdir(out) or not v["output_dir"] else False
        self._status("DISCO", tr("scrivibile") if ok else tr("cartella non valida"), theme.OK if ok else theme.ERR)

    # ---------------------------------------------------------------- componenti
    def _tool_status(self) -> None:
        card = tools.installed_firefox()
        if card:
            self.tool_label.configure(
                text=tr("Firefox {version} in {FIREFOX_DIR}\nscaricato {downloaded_utc} · sha512 {x}…", version=card.get('version', '?'), FIREFOX_DIR=tools.FIREFOX_DIR, downloaded_utc=card.get('downloaded_utc', '?'), x=card.get('installer_sha512', '')[:24]),
                text_color=theme.OK)
            self.tool_bar.set(1)
        else:
            self.tool_label.configure(text=tr("non scaricato: il browser forense userà il Firefox installato sul PC"),
                                      text_color=theme.WARN)
            self.tool_bar.set(0)

    def _capture_status(self) -> None:
        card = tools.installed_wireshark()
        if card:
            self.ws_label.configure(text=tr("Wireshark {version} in tools/wireshark\nsha256 {x}…", version=card.get('version', '?'), x=card.get('installer_sha256', '')[:24]), text_color=theme.OK)
            self.ws_bar.set(1)
        else:
            self.ws_label.configure(text=tr("non scaricato (facoltativo)"), text_color=theme.TEXT_SOFT)
            self.ws_bar.set(0)
        tcard = tor.installed()
        if tcard:
            self.tor_label.configure(text=tr("Tor {version} (tor {tv}) in tools/tor\nsha256 {x}…",
                                             version=tcard.get("version", "?"), tv=tcard.get("tor_version", "?"),
                                             x=tcard.get("package_sha256", "")[:24]), text_color=theme.OK)
            self.tor_bar.set(1)
        else:
            self.tor_label.configure(text=tr("non scaricato: con l'uscita Tor serve un Tor già attivo sul PC"),
                                     text_color=theme.TEXT_SOFT)
            self.tor_bar.set(0)
        ok, why = capture.available()
        self.pk_label.configure(text=(tr("pronto: ") if ok else tr("non disponibile: ")) + why,
                                text_color=theme.OK if ok else theme.WARN)
        self.pcap_label.configure(text=(tr("pronta: ") if ok else tr("non disponibile: ")) + why,
                                  text_color=theme.OK if ok else theme.WARN)

    def _tool_job(self, btn, label, bar, job, ok_text) -> None:
        """Scaricamento di un componente fuori dal thread dell'interfaccia, con avanzamento."""
        btn.configure(state="disabled")

        def progress(phase, done, total):
            def show():
                mb = f"  {done / 1e6:.0f} / {total / 1e6:.0f} MB" if total > 1 else ""
                label.configure(text=phase + mb, text_color=theme.TEXT_SOFT)
                bar.set(done / total if total else 0)
            self.ui(show)

        def run():
            try:
                card = job(progress)
                msg, kind = ok_text(card), "ok"
            except Exception as e:  # noqa: BLE001
                card, msg, kind = None, tr("Scaricamento non riuscito: {e}", e=e), "err"

            def done():
                btn.configure(state="normal")
                self._capture_status()
                self.say(msg, kind)
            self.ui(done)
        threading.Thread(target=run, daemon=True).start()

    def _download_wireshark(self) -> None:
        if self.acq and self.acq.running:
            self.say(tr("Chiudi la sessione prima di aggiornare Wireshark."), "err")
            return
        self._tool_job(self.btn_ws, self.ws_label, self.ws_bar, tools.install_wireshark,
                       lambda c: tr("Wireshark {version} scaricato e verificato in tools/wireshark.", version=c['version']))

    def _remove_wireshark(self) -> None:
        if self.acq and self.acq.running:
            self.say(tr("Chiudi la sessione prima di rimuovere Wireshark."), "err")
            return
        tools.remove_wireshark()
        self._capture_status()
        self.say(tr("Wireshark rimosso da tools/."))

    def _download_tor(self) -> None:
        if self.acq and self.acq.running:
            self.say(tr("Chiudi la sessione prima di aggiornare Tor."), "err")
            return
        self._tool_job(self.btn_tor, self.tor_label, self.tor_bar, tor.install,
                       lambda c: tr("Tor {version} scaricato e verificato in tools/tor.", version=c['version']))

    def _remove_tor(self) -> None:
        if self.acq and self.acq.running:
            self.say(tr("Chiudi la sessione prima di rimuovere Tor."), "err")
            return
        tor.remove()
        self._capture_status()
        self.say(tr("Tor rimosso da tools/."))

    def _download_firefox(self) -> None:
        if self.acq and self.acq.running:
            self.say(tr("Chiudi la sessione prima di aggiornare il browser."), "err")
            return
        self.btn_tool.configure(state="disabled")

        def progress(phase, done, total):
            def show():
                mb = f"  {done / 1e6:.0f} / {total / 1e6:.0f} MB" if total > 1 else ""
                self.tool_label.configure(text=phase + mb, text_color=theme.TEXT_SOFT)
                self.tool_bar.set(done / total if total else 0)
            self.ui(show)

        def run():
            try:
                card = tools.install_firefox_esr(progress)
                msg, kind = tr("Firefox {version} scaricato e verificato in tools/firefox.", version=card['version']), "ok"
            except Exception as e:  # noqa: BLE001
                msg, kind = tr("Scaricamento non riuscito: {e}", e=e), "err"

            def done():
                self.btn_tool.configure(state="normal")
                self._tool_status()
                self._detect_firefox()
                self.say(msg, kind)
            self.ui(done)
        threading.Thread(target=run, daemon=True).start()

    def _remove_firefox(self) -> None:
        if self.acq and self.acq.running:
            self.say(tr("Chiudi la sessione prima di rimuovere il browser."), "err")
            return
        tools.remove_firefox()
        self._tool_status()
        self._detect_firefox()
        self.say(tr("Firefox portable rimosso da tools/."))

    def _detect_firefox(self) -> None:
        if hasattr(self, "pcap_label"):
            self._capture_status()
        chosen = self.vars["firefox_path"].get().strip()
        self.ff = firefox.find(chosen)
        if chosen and not os.path.isfile(chosen):
            self.say(tr("{chosen} non esiste: uso il Firefox trovato sul PC.", chosen=chosen), "warn")
        if not self.ff:
            self.c_browser.set(tr("Firefox assente"))
            self.c_browser.value.configure(text_color=theme.ERR)
            self.ff_label.configure(text=tr("Firefox non trovato: scaricalo dalla scheda Componenti"),
                                    text_color=theme.ERR)
            self._status("GECKO", tr("non trovato"), theme.ERR)
            self._status("CANALE", "—")
            return
        esr = self.ff.is_esr
        self.c_browser.set(tr("Firefox {version}", version=self.ff.version))
        self.c_browser.value.configure(text_color=theme.TEXT)
        where = tr("portable, in tools/") if self.ff.portable else tr("installato sul PC")
        self.ff_label.configure(text=tr("{path}\n{x} · build {build_id} · {where}", path=self.ff.path, x=self.ff.label(), build_id=self.ff.build_id, where=where),
                                text_color=theme.OK if esr else theme.WARN, justify="left")
        self._status("GECKO", tr("Firefox {version}", version=self.ff.version), theme.OK)
        self._status("CANALE", "ESR" if esr else tr("{x} (consigliato ESR)", x=self.ff.channel or '?'),
                     theme.OK if esr else theme.WARN)
        self._hint("" if esr else tr("Trovato Firefox {version} canale '{channel}' installato sul PC: funziona, ma per "
                                     "acquisizioni ripetibili scarica Firefox ESR dalla scheda Componenti.", version=self.ff.version, channel=self.ff.channel))

    def _check_ntp(self) -> None:
        server = self.vars["ntp_server"].get().strip() or "pool.ntp.org"
        self.say(tr("Confronto l'ora con {server}…", server=server))

        def run():
            try:
                r = ntp.query(server)
                text, detail, color = f"{r['offset']:+.2f} s", (
                    tr("{server}: scarto {offset:+.3f} s, ritardo {x:.0f} ms", server=server, offset=r['offset'], x=r['delay'] * 1000)), (
                    theme.OK if abs(r["offset"]) < 2 else theme.WARN)
            except OSError as e:
                text, detail, color = tr("non verificata"), f"{server}: {e}", theme.ERR

            def show():
                self.ntp_text = text
                self.c_time.set(text)
                self.c_time.value.configure(text_color=color)
                self.ntp_label.configure(text=detail, text_color=color)
                self._status("ORA", text, color)
                self.say(tr("Ora del PC: ") + detail, "ok" if color == theme.OK else "warn")
            self.ui(show)
        threading.Thread(target=run, daemon=True).start()

    # ================================================================ marca temporale e firma
    def _pick_cert(self) -> None:
        cur = self.vars["sign_cert"].get().strip()
        p = filedialog.askopenfilename(parent=self, title=tr("Certificato dell'operatore"),
                                       initialdir=os.path.dirname(cur) if cur else None,
                                       filetypes=[(tr("Certificato PKCS#12"), "*.p12 *.pfx"), (tr("Tutti i file"), "*.*")])
        if p:
            self.vars["sign_cert"].set(os.path.normpath(p))

    def _pki_show(self, text: str, kind: str) -> None:
        color = {"err": theme.ERR, "warn": theme.WARN, "ok": theme.OK}.get(kind, theme.TEXT_SOFT)
        self.pki_label.configure(text=text, text_color=color)
        self.say(text, kind)

    def _test_tsa(self) -> None:
        """Marca temporale di prova su un file temporaneo: dice se la TSA risponde e se la marca si verifica."""
        urls = pki.tsa_list(self.vars["tsa_url"].get().strip() or "https://freetsa.org/tsr",
                            self.vars["tsa_fallback"].get())
        ok, why = pki.available()
        if not ok:
            self._pki_show(why, "err")
            return
        self._pki_show(tr("Provo {n_urls} TSA: ", n_urls=len(urls)) + ", ".join(urls) + "…", "")

        def run():
            import tempfile
            d = tempfile.mkdtemp(prefix="websnex-tsa-")
            path = os.path.join(d, "prova.txt")
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(f"WebSnex {__version__} prova della TSA {time.time()}\n")
                lines, good = [], 0
                for url in urls:                     # ognuna per conto suo: si vede quale funziona
                    try:
                        r = pki.timestamp(path, url)
                        tsa = (r.get("tsa_certificate") or {}).get("subject_cn") or r.get("tsa_name", "")
                        lines.append(tr("✔ {url}: marca del {gen_time_local} da {tsa}, verificata", url=url, gen_time_local=r['gen_time_local'], tsa=tsa))
                        good += 1
                    except Exception as e:  # noqa: BLE001
                        lines.append(f"✘ {url}: {e}")
                text = "\n".join(lines)
                kind = "ok" if good == len(urls) else ("warn" if good else "err")
            except Exception as e:  # noqa: BLE001
                text, kind = tr("TSA non utilizzabile: {e}", e=e), "err"
            finally:
                shutil.rmtree(d, ignore_errors=True)
            self.ui(lambda: self._pki_show(text, kind))
        threading.Thread(target=run, daemon=True).start()

    def _open_signer(self, path: str, on_ok, on_cancel=None, on_skip=None, error: str = "") -> None:
        """Chiede la password e apre il certificato; on_ok(signer) solo se il certificato è valido.
        Con on_skip la finestra offre anche «Prosegui senza firma» (con avviso specifico e conferma)."""
        ok, why = pki.available()
        if not ok:
            self._pki_show(why, "err")
            if on_cancel:
                on_cancel()
            return
        if not path or not os.path.isfile(path):
            self._show_tab("time")
            self._pki_show(tr("Firma del manifest: indica il certificato .p12 / .pfx dell'operatore."), "err")
            if on_cancel:
                on_cancel()
            return

        def got(pw: str) -> None:
            try:
                signer = pki.Signer.load(path, pw)
            except pki.PkiError as e:
                self._pki_show(tr("Certificato non aperto: {e}", e=e), "err")
                if on_skip:                      # all'avvio della sessione: si riprova o si sceglie di non firmare
                    self._open_signer(path, on_ok, on_cancel, on_skip, error=tr("Certificato non aperto: {e}", e=e))
                    return
                self._show_tab("time")
                if on_cancel:
                    on_cancel()
                return
            on_ok(signer)

        def skip() -> None:
            confirm(self, tr("Acquisire senza firma"),
                    tr("Il manifest di questa sessione NON sarà firmato con il certificato dell'operatore.\n\n"
                    "Le impronte SHA-256, il registro di audit a catena e la marca temporale (se attiva) restano, ma "
                    "nessuna firma attesterà chi ha chiuso la sessione: l'identità dell'operatore risulterà solo da "
                    "quanto scritto nel registro. La scelta viene annotata nel registro di audit e i report "
                    "indicheranno la sessione come «non firmata per scelta dell'operatore»."),
                    tr("Acquisisci senza firma"), on_skip, self.fonts,
                    on_cancel=lambda: self._open_signer(path, on_ok, on_cancel, on_skip))
        ask_password(self, tr("Certificato di firma"), tr("Password del certificato\n{x}\n\nServe a firmare il manifest alla chiusura della sessione; "
                                                      "non viene salvata.", x=os.path.basename(path)), got, self.fonts,
                     on_cancel=on_cancel, on_skip=skip if on_skip else None, error=error)

    def _test_cert(self) -> None:
        path = self.vars["sign_cert"].get().strip()

        def ok(signer) -> None:
            i = signer.info
            self._pki_show(tr("Certificato valido: {subject_cn} · emesso da {issuer_cn} · {key} · scade il {not_after_utc}", subject_cn=i['subject_cn'], issuer_cn=i['issuer_cn'], key=i.get('key', ''), not_after_utc=i['not_after_utc']), "ok")
        self._open_signer(path, ok)

    # ================================================================ report
    def make_report(self) -> None:
        """Report PDF del caso indicato nella scheda Caso corrente (tutte le sue sessioni)."""
        if self.acq and (self.acq.running or (self.acq.custody and not self.acq.custody.closed)):
            self.say(tr("Chiudi e sigilla la sessione prima di creare il report."), "err")
            return
        self._collect()
        s = Settings(**self.settings.as_dict())
        if not s.case_number:
            self._show_tab("case")
            self.say(tr("Indica il numero del caso di cui vuoi il report."), "err")
            return
        case_root = self._case_root(s)
        if cases.is_sealed(case_root):
            self.say(tr("Il caso {case_number} è sigillato: i report finali sono nella sua cartella reports.", case_number=s.case_number), "warn")
            return
        if not os.path.isfile(os.path.join(case_root, "audit.jsonl")):
            self.say(tr("Il caso {case_number} non ha ancora sessioni: nessun registro in {case_root}", case_number=s.case_number, case_root=case_root), "err")
            return
        self.btn_report.configure(state="disabled")

        def run():
            try:
                pdf, _html = report.build(case_root, s, lambda t: self.ui(lambda: self.say(tr("Report: ") + t)))
                msg, kind = tr("Report creato: {pdf}", pdf=pdf), "ok"
            except Exception as e:  # noqa: BLE001
                pdf, msg, kind = "", tr("Report non riuscito: {e}", e=e), "err"

            def done():
                self.btn_report.configure(state="normal")
                self.say(msg, kind)
                if self.session and self.session.winfo_exists():
                    self.session.write(time.strftime("%H:%M:%S") + "  " + msg, kind)
                if pdf and sys.platform == "win32":
                    os.startfile(pdf)  # noqa: S606
            self.ui(done)
        threading.Thread(target=run, daemon=True).start()

    # ================================================================ sessione
    def _pulse_start(self, on: bool) -> None:
        """Alone pulsante attorno a «Avvia nuova sessione nel browser», finché non lo premi."""
        self._pulse_on = on
        if not on:
            if getattr(self, "_pulse_job", None):
                self.after_cancel(self._pulse_job)
                self._pulse_job = None
                if not (self.acq and self.acq.running):
                    self.btn_start.configure(border_width=0)
            return
        if getattr(self, "_pulse_job", None):
            return
        lo, hi = (0x4a, 0x63, 0xb5), (0xc7, 0xd4, 0xff)
        step = {"t": 0}

        def tick() -> None:
            if not self._pulse_on or not self.btn_start.winfo_exists():
                self._pulse_job = None
                return
            import math
            k = (1 - math.cos(step["t"] * math.pi / 10)) / 2          # 0..1..0 in 20 passi (circa 1,6 s)
            col = "#%02x%02x%02x" % tuple(int(a + (b - a) * k) for a, b in zip(lo, hi))
            self.btn_start.configure(border_width=3, border_color=col)
            step["t"] += 1
            self._pulse_job = self.after(80, tick)
        tick()

    def _toggle_session(self) -> None:
        self._pulse_start(False)
        if self.acq and self.acq.running:
            self.run_bg(self.acq.stop)
            return
        if self.acq and not self.acq.stopping and self.session and self.session.winfo_exists() \
                and not self.session._done:
            return                                    # avvio in corso
        self._collect()
        s = self.settings
        missing = [k for k, _l in REQUIRED_FIELDS if not str(getattr(s, k) or "").strip()]
        self._mark_missing(missing)
        if missing:
            self._show_tab("case")
            labels = dict(REQUIRED_FIELDS)
            self.say(tr("Per avviare la sessione compila nella scheda Caso corrente: ")
                     + ", ".join(tr(labels[k]) for k in missing) + ".", "err")
            first = self.entries.get(missing[0])
            if first is not None:
                first.focus_set()
            return
        if cases.is_sealed(self._case_root(s)):
            self.say(tr("Il caso {case_number} è chiuso e sigillato: apri un nuovo caso dalla scheda Casi.", case_number=s.case_number), "err")
            self.open_cases()
            return
        if s.proxy_mode in ("HTTP", "SOCKS5") and not (s.proxy_host and s.proxy_port.isdigit()):
            self._show_tab("net")
            self.say(tr("Uscita {proxy_mode}: indica host e porta del proxy.", proxy_mode=s.proxy_mode), "err")
            return
        if s.dns_mode == "personalizzato" and not dnsconf.custom_servers(s.dns_custom):
            self._show_tab("net")
            self.say(tr("DNS personalizzato: indica almeno un indirizzo IP valido."), "err")
            return
        if not firefox.find(s.firefox_path):
            self._show_tab("tools")
            self.say(tr("Firefox non trovato: scaricalo dalla scheda Componenti."), "err")
            return
        if not writable(s.output_dir or DEFAULT_CASES_DIR):
            self._show_tab("output")
            self.say(tr("La cartella dei casi non è scrivibile."), "err")
            return
        if s.write_manifest and (s.tsa_enabled or s.sign_enabled):
            ok, why = pki.available()
            if not ok:
                self._show_tab("time")
                self._pki_show(tr("Marca temporale e firma non disponibili: ") + why, "err")
                return
            if s.tsa_enabled and not s.tsa_url.lower().startswith(("https://", "http://")):
                self._show_tab("time")
                self._pki_show(tr("Marca temporale: indica l'indirizzo del servizio TSA (https://…)."), "err")
                return
        self.btn_start.configure(state="disabled")
        self._ask_start_url(s, lambda: self._open_session(s),
                            lambda: self.btn_start.configure(state="normal"))

    def _open_session(self, s: Settings) -> None:
        self._save(quiet=True)
        if not os.path.isfile(os.path.join(self._case_root(s), cases.CASE_FILE)):
            err = self.case_manager.create(Settings(**s.as_dict()))   # il caso nasce con i dati della scheda
            if err:
                self.say(tr("Non riesco a creare il caso: {err}", err=err), "err")
                self.btn_start.configure(state="normal")
                return
        if s.write_manifest and s.sign_enabled:
            self.btn_start.configure(state="disabled")
            self._open_signer(s.sign_cert, lambda signer: self._launch(s, signer),
                              lambda: self.btn_start.configure(state="normal"),
                              on_skip=lambda: self._launch(s, None, sign_skipped=True))
            return
        self._launch(s, None)

    def _ask_start_url(self, s: Settings, on_ok, on_cancel) -> None:
        """Nuova sessione: chiede l'indirizzo da cui il browser forense parte (vuoto = pagina bianca)."""
        f = self.fonts
        win = ctk.CTkToplevel(self)
        win.title(tr("Nuova sessione"))
        win.resizable(False, False)
        win.transient(self)
        box = ctk.CTkFrame(win, fg_color=theme.PANEL, border_width=1, border_color=theme.BORDER, corner_radius=4)
        box.pack(fill="both", expand=True, padx=10, pady=10)
        ctk.CTkLabel(box, text=tr("NUOVA SESSIONE  ·  CASO {case_number}", case_number=s.case_number), font=f.title, text_color=theme.TEXT_DIM,
                     anchor="w").pack(fill="x", padx=18, pady=(16, 6))
        ctk.CTkLabel(box, text=tr("Dove si svolge questa sessione, chi è presente e con quale indirizzo apro il "
                               "browser forense. Tutto finisce nel registro di audit, nel manifest e nel report "
                               "della sessione. Luogo e indirizzo sono obbligatori."),
                     font=f.body, text_color=theme.TEXT, justify="left", anchor="w",
                     wraplength=460).pack(fill="x", padx=18, pady=(0, 10))

        def labelled(text: str, value: str, placeholder: str, mono: bool = False) -> ctk.CTkEntry:
            ctk.CTkLabel(box, text=text.upper(), font=f.caption, text_color=theme.TEXT_FAINT,
                         anchor="w").pack(fill="x", padx=18)
            e = ctk.CTkEntry(box, height=30, font=f.mono if mono else f.body, width=460,
                             placeholder_text=placeholder)
            e.pack(fill="x", padx=18, pady=(2, 8))
            if value:
                e.insert(0, value)
            return e

        e_place = labelled(tr("Luogo"), s.place, tr("es. Verona, sede dello studio"))
        e_people = labelled(tr("Presenti"), s.attendees, tr("altre persone che assistono (vuoto = nessuno)"))
        entry = labelled(tr("Indirizzo da aprire"), s.start_url, "https://…", mono=True)
        err = ctk.CTkLabel(box, text="", font=f.small, text_color=theme.ERR, anchor="w")
        err.pack(fill="x", padx=18, pady=(0, 10))
        row = ctk.CTkFrame(box, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=(0, 16))
        done = {"v": False}

        def close() -> None:
            try:
                win.grab_release()
            except Exception:  # noqa: BLE001
                pass
            win.destroy()

        def cancel() -> None:
            if not done["v"]:
                done["v"] = True
                close()
                on_cancel()

        def ok() -> None:
            if done["v"]:
                return
            url = entry.get().strip()
            if not url:
                err.configure(text=tr("Manca l'indirizzo da aprire: senza indirizzo il browser non parte."))
                entry.focus_set()
                return
            url, why = check_url(url)
            if why:
                err.configure(text=tr("Indirizzo non valido: {why}. Esempio: https://www.esempio.it", why=why))
                entry.focus_set()
                return
            place, people = e_place.get().strip(), e_people.get().strip()
            if not place:
                err.configure(text=tr("Indica il luogo delle operazioni."))
                e_place.focus_set()
                return
            done["v"] = True
            close()
            for key, value in (("start_url", url), ("place", place), ("attendees", people)):
                setattr(s, key, value)
                setattr(self.settings, key, value)
            on_ok()

        button(row, tr("▶  Apri il browser"), ok, primary=True, width=170).pack(side="right")
        button(row, tr("Annulla"), cancel).pack(side="right", padx=(0, 8))
        win.protocol("WM_DELETE_WINDOW", cancel)
        win.bind("<Escape>", lambda _e: cancel())
        for e in (e_place, e_people, entry):
            e.bind("<Return>", lambda _e: ok())
        win.update_idletasks()
        w, h = win.winfo_reqwidth(), win.winfo_reqheight()
        x = self.winfo_rootx() + (self.winfo_width() - w) // 2
        y = self.winfo_rooty() + (self.winfo_height() - h) // 3
        win.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        frameless.style_titlebar(win, theme.BG, theme.TEXT_SOFT, theme.BORDER)
        win.after(50, lambda: (win.lift(), win.focus_force(), win.grab_set(), entry.focus_set(),
                               entry.select_range(0, "end")) if win.winfo_exists() else None)
        if not s.place:
            win.after(80, lambda: e_place.focus_set() if win.winfo_exists() else None)

    def _launch(self, s: Settings, signer, sign_skipped: bool = False) -> None:
        if self.session and self.session.winfo_exists():
            self.session.destroy()
        self.acq = Acquisition(Settings(**s.as_dict()), lambda kind, payload: self.ui_queue.put((kind, payload)))
        self.acq.signer = signer
        self.acq.sign_skipped = sign_skipped
        self.session = SessionWindow(self, self.acq)
        self.btn_start.configure(state="disabled")
        self._show_state(tr("Avvio del browser…"), theme.WARN)
        acq = self.acq

        def start():
            try:
                acq.start()
            except Exception as e:  # noqa: BLE001
                self.ui_queue.put(("log", (time.strftime("%H:%M:%S") + tr("  avvio non riuscito: {e}", e=e), "err")))
                if acq.custody and not acq.stopping:
                    acq.stop(tr("avvio non riuscito: {e}", e=e))
                else:
                    self.ui_queue.put(("state", "failed"))
        threading.Thread(target=start, daemon=True).start()

    def _show_state(self, text: str, color: str) -> None:
        self.state_dot.configure(text_color=color)
        self.state_label.configure(text=text, text_color=theme.TEXT if color == theme.OK else theme.TEXT_SOFT)

    def _session_state(self, state: str) -> None:
        if self.session and self.session.winfo_exists():
            self.session.set_state(state)
        if state in ("running", "stopped", "failed") and getattr(self, "case_manager", None):
            self.after(300, self.case_manager.refresh)
        if state in ("stopped", "failed") and getattr(self, "_closing", False):
            self.after(400, self._close_if_requested)         # chiusura chiesta durante il sigillo
        if state == "running":
            self._apply_case_lock()
            self._show_state(tr("Acquisizione in corso"), theme.OK)
            self.btn_start.configure(state="normal", text=tr("■  Chiudi e sigilla"), fg_color="transparent",
                                     hover_color=theme.HOVER, border_width=1, border_color=theme.ERR,
                                     text_color=theme.ERR)
        elif state == "stopping":
            self._show_state(tr("Chiusura…"), theme.WARN)
            self.btn_start.configure(state="disabled")
        else:
            self._show_state(tr("Browser fermo"), theme.TEXT_FAINT)
            self.btn_start.configure(state="normal", text=tr("▶  Avvia nuova sessione nel browser"), fg_color=theme.BTN,
                                     hover_color=theme.BTN_HOVER, border_width=0, text_color=theme.BTN_TEXT)

    # ---------------------------------------------------------------- lingua
    def _set_language(self, name: str) -> None:
        code = next((c for c, n in LANGUAGES.items() if n == name), "it")
        if code == language():
            return
        if self.acq and (self.acq.running or self.acq.stopping):
            self.lang_menu.set(LANGUAGES[language()])
            self.say(tr("Chiudi la sessione prima di cambiare lingua."), "err")
            return
        self._collect()
        set_language(code)
        self.settings.language = code
        self.settings.save(CONFIG_FILE)
        self._rebuild()

    def _rebuild(self) -> None:
        """Ricostruisce la finestra principale nella nuova lingua (le finestre a parte restano aperte)."""
        if self._summary_job:
            self.after_cancel(self._summary_job)
            self._summary_job = None
        for w in self.winfo_children():
            if not isinstance(w, tk.Toplevel):
                w.destroy()
        self.vars = {}
        self.ntp_text = tr("non verificata")
        self._build()
        self._show_tab("general")
        self._detect_firefox()
        self._tool_status()
        self._capture_status()
        self._refresh_summary()
        self._apply_case_lock()
        self.say(tr("Lingua: {name}", name=LANGUAGES[language()]), "ok")

    def session_closed(self) -> None:
        self.session = None

    CLOSE_GIVE_UP_S = 300              # sigillo che non finisce: dopo 5 minuti un nuovo clic chiude comunque

    def _acq_busy(self) -> bool:
        """Sessione aperta o in chiusura: il registro di audit non è ancora chiuso."""
        acq = self.acq
        return bool(acq and acq.custody and not acq.custody.closed and (acq.running or acq.stopping))

    def _on_close(self) -> None:
        """Chiusura: un'acquisizione aperta viene prima sigillata; WebSnex si chiude da solo quando ha finito.
        Mai uscire mentre il sigillo e' in corso: i thread di lavoro morirebbero a meta' (manifest, marca, HAR)."""
        acq = self.acq
        if self._acq_busy():
            first = not getattr(self, "_closing", False)
            if not first and time.time() - self._closing_since > self.CLOSE_GIVE_UP_S:
                self._save(quiet=True)
                self.destroy()
                return
            if first:
                self._closing, self._closing_since = True, time.time()
                self.settings.open_folder_at_end = False
                if not acq.stopping:
                    self.run_bg(lambda: acq.stop(tr("programma chiuso dall'operatore")))
            msg = tr("Chiusura e sigillo dell'acquisizione in corso: WebSnex si chiude da solo appena ha finito.")
            self.say(msg, "warn")
            if self.session and self.session.winfo_exists():
                self.session.write(time.strftime("%H:%M:%S") + "  " + msg, "warn")
            return
        self._save(quiet=True)
        self.destroy()

    def _close_if_requested(self) -> None:
        if getattr(self, "_closing", False) and not self._acq_busy():
            self._save(quiet=True)
            self.destroy()


def main(argv=None) -> int:
    App().mainloop()
    return 0
