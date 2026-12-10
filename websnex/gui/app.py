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
import subprocess
import sys
import threading
import time
import tkinter as tk
import traceback
from tkinter import filedialog

import customtkinter as ctk

from .. import __version__, capture, custody, firefox, ntp, report, tools
from ..acquisition import _safe
from ..acquisition import Acquisition
from ..paths import CONFIG_FILE, DEFAULT_CASES_DIR, TOOLS_DIR, writable
from ..settings import PROFILE_MODES, PROXY_MODES, Settings
from . import frameless, theme
from .session import SessionWindow
from .widgets import Card, StatCard, TabBar, button, caption, rule, window_buttons

APP_NAME = "WebSnex"
CREDITS = "Andrea Cumini - andrea@osintinfo.net - www.osintinfo.net"
DEFAULT_SIZE = "1280x800"
MIN_SIZE = (1040, 660)
SIDE_WIDTH = 228
SOON = "  · in arrivo"
TABS = (("case", "Caso"), ("output", "Destinazione"), ("net", "Percorso di rete"), ("evidence", "Prove"),
        ("seal", "Sigilli"), ("time", "Tempo e firma"), ("browser", "Browser"), ("tools", "Componenti"))


class EntryVar:
    """Il testo di una casella, con get/set come una variabile Tk (che in CustomTkinter spegne il segnaposto)."""

    def __init__(self, entry: ctk.CTkEntry) -> None:
        self.entry = entry

    def get(self) -> str:
        return self.entry.get()

    def set(self, value: str) -> None:
        self.entry.delete(0, "end")
        self.entry.insert(0, value)


class App(ctk.CTk):
    def __init__(self) -> None:
        theme.apply()
        super().__init__()
        self.title(APP_NAME)
        self.settings = Settings.load(CONFIG_FILE)
        self.minsize(*MIN_SIZE)
        self.geometry(DEFAULT_SIZE)
        theme.set_icon(self)
        self.frameless = frameless.make_frameless(self, border_color=theme.BORDER)
        self.fonts = theme.Fonts()
        self.ui_queue: queue.Queue = queue.Queue()
        self.vars: dict = {}
        self.acq: Acquisition | None = None
        self.session: SessionWindow | None = None
        self.ff: firefox.FirefoxInfo | None = None
        self.ntp_text = "non verificata"
        self._summary_job = None
        self.report_callback_exception = self._tk_exception
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self._build()
        self._show_tab("case")
        self._detect_firefox()
        self._tool_status()
        self._capture_status()
        self._refresh_summary()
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
        ctk.CTkLabel(head, text="WEBSNEX / CONFIGURAZIONE", anchor="w", font=self.fonts.caption,
                     text_color=theme.TEXT_FAINT, height=14).pack(anchor="w")
        ctk.CTkLabel(head, text="Prepara l'acquisizione", anchor="w", font=self.fonts.page,
                     text_color=theme.TEXT).pack(anchor="w")
        self.hint_label = ctk.CTkLabel(main, text="", font=self.fonts.small, text_color=theme.WARN,
                                       anchor="w", justify="left")
        self.hint_label.grid(row=1, column=0, sticky="ew", padx=22, pady=(6, 0))
        self.hint_label.grid_remove()

        # riepilogo in alto: cosa finirà nel registro di audit
        stats = ctk.CTkFrame(main, fg_color="transparent", corner_radius=0)
        stats.grid(row=2, column=0, sticky="ew", padx=14, pady=(10, 0))
        small = ctk.CTkFont(family=theme.mono_font(), size=15, weight="bold")
        self.c_case = StatCard(stats, "Caso", self.fonts)
        self.c_operator = StatCard(stats, "Operatore", self.fonts)
        self.c_browser = StatCard(stats, "Motore", self.fonts)
        self.c_net = StatCard(stats, "Uscita in rete", self.fonts)
        self.c_time = StatCard(stats, "Orologio", self.fonts)
        for i, c in enumerate((self.c_case, self.c_operator, self.c_browser, self.c_net, self.c_time)):
            c.value.configure(font=small, height=28)
            c.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else theme.GAP, 0))
            stats.grid_columnconfigure(i, weight=1, uniform="stat")

        content = ctk.CTkFrame(main, fg_color="transparent", corner_radius=0)
        content.grid(row=3, column=0, sticky="nsew", padx=14, pady=(theme.GAP, 12))
        content.grid_columnconfigure(0, weight=1)
        content.grid_rowconfigure(1, weight=1)
        self.tabbar = TabBar(content, self.fonts, list(TABS), self._show_tab)
        self.tabbar.grid(row=0, column=0, sticky="w")
        self.pages: dict[str, ctk.CTkScrollableFrame] = {}
        for key, _label in TABS:
            page = ctk.CTkScrollableFrame(content, fg_color="transparent", corner_radius=0)
            page.grid_columnconfigure(0, weight=1, uniform="col")
            page.grid_columnconfigure(1, weight=1, uniform="col")
            self.pages[key] = page
        self._build_pages()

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
        tag = ctk.CTkLabel(chip, text="CASO", font=self.fonts.caption, text_color=theme.TEXT_FAINT)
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
        self.state_label = ctk.CTkLabel(right, text="Browser fermo", font=self.fonts.bold,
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

        section("Sessione")
        self.btn_start = button(side, "▶  Apri browser forense", self._toggle_session, primary=True, height=38)
        place(self.btn_start)
        note = ctk.CTkLabel(side, text="Apre Firefox con un profilo isolato in una finestra a parte e annota "
                                       "ogni operazione nel registro di audit del caso. Chiudendo, la sessione "
                                       "viene sigillata con gli hash.",
                            font=self.fonts.small, text_color=theme.TEXT_DIM, justify="left",
                            anchor="w", wraplength=SIDE_WIDTH - 36)
        place(note, pady=(4, 2))

        section("Casi")
        place(button(side, "Salva configurazione", self._save))
        place(button(side, "Apri cartella dei casi", lambda: self.open_dir(self._cases_dir())))
        self.btn_report = button(side, "⎙  Report PDF del caso", self.make_report)
        place(self.btn_report)
        place(button(side, "⛓  Controlla un registro…", self._verify_custody))

        section("Verifiche")
        place(button(side, "◷  Confronta l'ora con NTP", self._check_ntp))
        place(button(side, "Aggiorna lo stato dei componenti", self._detect_firefox))

        section("Stato")
        box = ctk.CTkFrame(side, fg_color=theme.PANEL_2, corner_radius=4, border_width=1,
                           border_color=theme.BORDER)
        place(box)
        box.grid_columnconfigure(2, weight=1)
        self.status_rows = {}
        keys = ("GECKO", "CANALE", "RETE", "ORA", "DISCO")
        for i, key in enumerate(keys):
            dot = ctk.CTkLabel(box, text="●", font=(theme.mono_font(), 11), text_color=theme.TEXT_FAINT, width=12)
            dot.grid(row=i, column=0, padx=(10, 6), pady=(8 if i == 0 else 2, 8 if i == len(keys) - 1 else 2))
            ctk.CTkLabel(box, text=key, font=self.fonts.caption, text_color=theme.TEXT_FAINT, width=52,
                         anchor="w").grid(row=i, column=1, sticky="w")
            val = ctk.CTkLabel(box, text="—", font=self.fonts.small, text_color=theme.TEXT_SOFT, anchor="w")
            val.grid(row=i, column=2, sticky="ew", padx=(0, 8))
            self.status_rows[key] = (dot, val)
        side.grid_rowconfigure(r, weight=1)
        r += 1
        ctk.CTkLabel(side, text="profilo isolato · catena di hash", font=self.fonts.tiny,
                     text_color=theme.TEXT_FAINT).grid(row=r, column=0, sticky="w", padx=20, pady=12)

    # ---------------------------------------------------------------- schede della configurazione
    def _build_pages(self) -> None:
        s, f = self.settings, self.fonts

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
            caption(c.body, label, f).grid(row=c._r, column=0, sticky="w", padx=(0, 10), pady=4)
            e = ctk.CTkEntry(c.body, height=30, font=f.mono if mono else f.body, placeholder_text=placeholder)
            if getattr(s, key):
                e.insert(0, str(getattr(s, key)))
            e.grid(row=c._r, column=1, sticky="ew", pady=4)
            self.vars[key] = EntryVar(e)
            if browse:
                button(c.body, "Sfoglia…", browse, width=84).grid(row=c._r, column=2, padx=(theme.GAP, 0))
            e.bind("<KeyRelease>", lambda _e: self._summary_later(), add="+")
            c._r += 1
            return e

        def switch(c, key, text, soon=False):
            var = tk.BooleanVar(value=bool(getattr(s, key)) and not soon)
            self.vars[key] = var
            w = ctk.CTkSwitch(c.body, text=text + (SOON if soon else ""), variable=var, font=f.body,
                              command=self._summary_later)
            if soon:
                w.configure(state="disabled")
            w.grid(row=c._r, column=0, columnspan=3, sticky="w", pady=4)
            c._r += 1
            return w

        def choice(c, key, label, values):
            caption(c.body, label, f).grid(row=c._r, column=0, sticky="w", padx=(0, 10), pady=4)
            var = tk.StringVar(value=getattr(s, key) if getattr(s, key) in values else values[0])
            self.vars[key] = var
            # scelta a segmenti: il menu a tendina di CustomTkinter dentro un'area scorrevole entra in un ciclo di ridisegno
            m = ctk.CTkSegmentedButton(c.body, variable=var, values=list(values), height=30, font=f.body,
                                       fg_color=theme.INPUT, selected_color=theme.ACCENT_DIM,
                                       selected_hover_color=theme.BTN_HOVER, unselected_color=theme.INPUT,
                                       unselected_hover_color=theme.HOVER, text_color=theme.TEXT,
                                       corner_radius=4, command=lambda _v: self._summary_later())
            m.grid(row=c._r, column=1, sticky="w", pady=4)
            c._r += 1
            return m

        # ---- Fascicolo
        c = card("case", "Il caso", 0, 0)
        note(c, "Questi dati identificano il caso: danno il nome alla sua cartella e sono ripetuti nel "
                "registro di audit a ogni sessione. Il numero è obbligatorio.")
        field(c, "case_number", "Numero", "es. 1234/2026 R.G.N.R.")
        field(c, "case_title", "Oggetto", "di che cosa si tratta")
        field(c, "authority", "Disposto da", "autorità giudiziaria o committente")
        field(c, "assignment", "Incarico", "atto e data, es. delega del 3.12.2026")
        field(c, "party", "Parti", "soggetti interessati")
        field(c, "case_notes", "Note", "quesito, riferimenti")
        c = card("case", "Chi opera", 0, 1)
        note(c, "Chi siede davanti al browser. Ogni riga del registro di audit porta il suo nome, insieme al "
                "nome del PC e all'utente di Windows. L'operatore è obbligatorio.")
        field(c, "operator_name", "Operatore", "nome e cognome")
        field(c, "operator_role", "Qualifica", "es. consulente tecnico, ufficiale di p.g.")
        field(c, "operator_id", "Matricola", "matricola, tessera o iscrizione all'albo")
        field(c, "agency", "Ente / studio")
        field(c, "operator_contact", "Recapito", "email o telefono")
        c = card("case", "Le operazioni", 1, 0, span=2)
        note(c, "Dove si svolgono le operazioni, chi è presente e da quale pagina si comincia. L'indirizzo è "
                "quello che il browser forense apre appena pronto: lascialo vuoto per partire da una pagina "
                "bianca.")
        field(c, "place", "Luogo", "es. Verona, sede dello studio")
        field(c, "attendees", "Presenti", "altre persone che assistono")
        field(c, "start_url", "Indirizzo", "https://…", mono=True)

        # ---- Destinazione
        c = card("output", "Dove finiscono le prove", 0, 0, span=2)
        note(c, "Ogni caso ha la sua cartella con il registro di audit (audit.jsonl); dentro, ogni sessione "
                "ha una cartella con data e ora, mai riusata: istantanee, sorgenti, registro di rete e "
                "manifest con gli hash. Vuoto = cartella 'cases' accanto al programma.")
        field(c, "output_dir", "Cartella", DEFAULT_CASES_DIR, mono=True, browse=self._pick_output)
        switch(c, "open_folder_at_end", "Apri la cartella quando l'acquisizione viene sigillata")

        # ---- Percorso di rete
        c = card("net", "Da dove esci", 0, 0)
        note(c, "Il browser forense esce in rete direttamente oppure da un proxy. 'Tor' usa il servizio Tor "
                "già avviato sul PC (SOCKS5 su 127.0.0.1:9050 se non indichi altro). Il proxy vale solo per "
                "il browser forense, non per il resto del PC.")
        choice(c, "proxy_mode", "Uscita", PROXY_MODES)
        field(c, "proxy_host", "Host", "es. 127.0.0.1", mono=True)
        field(c, "proxy_port", "Porta", "es. 8080 · 1080 · 9050", mono=True)
        switch(c, "proxy_remote_dns", "SOCKS5: i nomi li risolve il proxy (nessuna fuga DNS)")
        field(c, "vpn_note", "VPN in uso", "annotata nel registro, es. Mullvad · Stoccolma")
        c = card("net", "Fotografia della rete", 0, 1)
        note(c, "Prima di navigare WebSnex fissa nella cartella del caso com'era la rete in quel momento. L'IP pubblico "
                "è quello visto dal browser stesso, quindi dietro lo stesso proxy o VPN. DNS e traceroute "
                "partono dal PC: con un proxy attivo vengono saltati per non scoprire l'IP reale.")
        switch(c, "record_public_ip", "IP pubblico di uscita")
        field(c, "ip_check_url", "Servizio IP", mono=True)
        switch(c, "pre_dns", "Indirizzi IP del sito (DNS)")
        switch(c, "pre_whois", "Intestatario del dominio (whois)")
        switch(c, "pre_trace", "Strada fino al sito (traceroute)")
        c = card("net", "Traffico grezzo", 1, 0, span=2)
        note(c, "Oltre al registro HTTP del browser, la copia completa dei pacchetti (pcapng) della scheda di "
                "rete da cui il PC esce: contiene tutto il traffico del PC in quei minuti, non solo quello del "
                "browser forense, quindi chiudi gli altri programmi. La fa dumpcap, il motore di Wireshark, con "
                "il driver Npcap (scheda Componenti); dove Npcap manca si usa pktmon di Windows, che chiede "
                "l'avvio come amministratore. Con le chiavi TLS il traffico cifrato della sessione si può "
                "rileggere in chiaro con Wireshark.")
        switch(c, "pcap", "Copia dei pacchetti in pcapng")
        switch(c, "tls_keys", "Salva anche le chiavi TLS della sessione")
        self.pcap_label = ctk.CTkLabel(c.body, text="", font=f.mono, text_color=theme.TEXT_SOFT, anchor="w")
        self.pcap_label.grid(row=c._r, column=0, columnspan=3, sticky="ew", pady=(6, 0))

        # ---- Prove
        c = card("evidence", "Che cosa si può fissare", 0, 0)
        note(c, "I tipi di prova disponibili nella finestra della sessione. Ogni file viene sigillato con "
                "l'hash nel momento in cui nasce.")
        switch(c, "shot_visible", "Istantanea dell'area visibile (PNG)")
        switch(c, "shot_full_page", "Istantanea della pagina intera (PNG)")
        switch(c, "save_html", "Sorgente della pagina così com'è nel browser (DOM)")
        switch(c, "shot_on_load", "Un'istantanea da sola a ogni pagina caricata")
        c = card("evidence", "Registrazione continua", 0, 1)
        note(c, "Quello che viene registrato da solo per tutta la sessione, senza che l'operatore faccia nulla.")
        switch(c, "html_on_load", "Sorgente e impronta di ogni pagina caricata")
        switch(c, "hash_downloads", "File scaricati nella cartella della sessione, con impronta")
        switch(c, "network_log", "Registro HTTP: ogni richiesta e risposta, con intestazioni e orari")
        switch(c, "har_export", "Archivio HAR 1.2", soon=True)
        switch(c, "video", "Filmato della sessione", soon=True)
        field(c, "video_fps", "Fotogrammi/s", "15", mono=True)

        # ---- Sigilli
        c = card("seal", "Impronte dei file", 0, 0)
        note(c, "SHA-256 è sempre calcolato su ogni prova. MD5 e SHA-1 si possono aggiungere per i "
                "laboratori che li chiedono ancora: da soli non bastano più.")
        on = ctk.CTkSwitch(c.body, text="SHA-256  · sempre attivo", font=f.body)
        on.select()
        on.configure(state="disabled")
        on.grid(row=c._r, column=0, columnspan=3, sticky="w", pady=4)
        c._r += 1
        switch(c, "hash_sha1", "Aggiungi SHA-1")
        switch(c, "hash_md5", "Aggiungi MD5")
        c = card("seal", "Registro di audit e manifest", 0, 1)
        note(c, "Il registro di audit del caso annota ogni operazione, con ora, sessione e operatore. Ogni "
                "riga porta l'impronta della precedente: togliere o cambiare una riga rompe la catena. Il "
                "manifest elenca ogni file della sessione con la sua impronta. 'Controlla un registro…' nel "
                "menu ricalcola la catena.")
        switch(c, "hash_chain", "Registro di audit a catena di hash")
        switch(c, "write_manifest", "Manifest con le impronte alla chiusura (manifest.json + .sha256)")

        # ---- Tempo e firma
        c = card("time", "Ora certa", 0, 0)
        note(c, "All'apertura di ogni acquisizione l'orologio del PC viene confrontato con un server NTP e lo "
                "scarto finisce nel registro. Gli orari sono sempre scritti in UTC e in ora locale.")
        switch(c, "ntp_check", "Confronta l'ora del PC con NTP")
        field(c, "ntp_server", "Server NTP", "pool.ntp.org", mono=True)
        self.ntp_label = ctk.CTkLabel(c.body, text="", font=f.mono, text_color=theme.OK, anchor="w")
        self.ntp_label.grid(row=c._r, column=0, columnspan=3, sticky="ew", pady=(6, 0))
        c = card("time", "Marca temporale e firma", 0, 1)
        note(c, "Una marca temporale RFC 3161 sul manifest prova che la sessione esisteva a quell'ora; la "
                "firma con il certificato dell'operatore dice chi lo ha chiuso.")
        switch(c, "tsa_enabled", "Marca temporale RFC 3161 sul manifest", soon=True)
        field(c, "tsa_url", "Servizio TSA", mono=True)
        switch(c, "sign_enabled", "Firma del manifest", soon=True)
        field(c, "sign_cert", "Certificato", ".p12 / .pfx", mono=True)

        # ---- Browser
        c = card("browser", "Motore Gecko", 0, 0)
        note(c, "Il browser forense è Firefox, guidato con WebDriver BiDi. Vuoto = il Firefox ESR portable "
                "scaricato nella scheda Componenti; se manca, quello installato sul PC.")
        field(c, "firefox_path", "firefox.exe", "rilevamento automatico", mono=True, browse=self._pick_firefox)
        self.ff_label = ctk.CTkLabel(c.body, text="", font=f.mono, text_color=theme.OK, anchor="w")
        self.ff_label.grid(row=c._r, column=0, columnspan=3, sticky="ew", pady=(6, 0))
        c = card("browser", "Profilo isolato", 0, 1)
        note(c, "Il browser forense non tocca mai il tuo Firefox: parte con un profilo vuoto, senza "
                "cronologia, cookie, estensioni, telemetria o aggiornamenti. Di norma il profilo viene "
                "eliminato alla chiusura; conservalo se servono cookie e cache della sessione.")
        choice(c, "profile_mode", "Profilo", PROFILE_MODES)
        switch(c, "disable_cache", "Niente cache su disco")
        field(c, "accept_language", "Lingue", "it-IT, it, en-US, en", mono=True)
        field(c, "window_width", "Larghezza", "1366", mono=True)
        field(c, "window_height", "Altezza", "900", mono=True)

        # ---- Componenti
        c = card("tools", "Firefox ESR portable", 0, 0, span=2)
        note(c, "Il motore del browser forense. Viene scaricato dal sito di Mozilla nella cartella 'tools' del "
                "programma, confrontato con l'impronta SHA-512 pubblicata da Mozilla ed estratto senza "
                "installare nulla sul PC. Resta fermo alla versione scaricata (niente aggiornamenti "
                "automatici): versione, origine e impronta finiscono nel registro di audit.")
        self.tool_label = ctk.CTkLabel(c.body, text="", font=f.mono, text_color=theme.TEXT_SOFT, anchor="w",
                                       justify="left")
        self.tool_label.grid(row=c._r, column=0, columnspan=3, sticky="ew")
        self.tool_bar = ctk.CTkProgressBar(c.body, height=4)
        self.tool_bar.set(0)
        self.tool_bar.grid(row=c._r + 1, column=0, columnspan=3, sticky="ew", pady=(8, 10))
        row = ctk.CTkFrame(c.body, fg_color="transparent")
        row.grid(row=c._r + 2, column=0, columnspan=3, sticky="w")
        self.btn_tool = button(row, "Scarica / aggiorna", self._download_firefox, primary=True, width=150)
        self.btn_tool.pack(side="left")
        button(row, "Rimuovi", self._remove_firefox, danger=True, width=110).pack(side="left", padx=(theme.GAP, 0))
        button(row, "Apri cartella tools", lambda: self.open_dir(TOOLS_DIR), width=150).pack(
            side="left", padx=(theme.GAP, 0))
        c = card("tools", "Wireshark · dumpcap", 1, 0)
        note(c, "Il motore che copia i pacchetti di rete. Il pacchetto ufficiale di Wireshark viene scaricato, "
                "confrontato con l'impronta SHA-256 pubblicata da Wireshark ed estratto in 'tools' senza "
                "installarlo. Nella stessa cartella c'è anche Wireshark, per rileggere le catture.")
        self.ws_label = ctk.CTkLabel(c.body, text="", font=f.mono, text_color=theme.TEXT_SOFT, anchor="w",
                                     justify="left")
        self.ws_label.grid(row=c._r, column=0, columnspan=3, sticky="ew")
        self.ws_bar = ctk.CTkProgressBar(c.body, height=4)
        self.ws_bar.set(0)
        self.ws_bar.grid(row=c._r + 1, column=0, columnspan=3, sticky="ew", pady=(8, 10))
        row = ctk.CTkFrame(c.body, fg_color="transparent")
        row.grid(row=c._r + 2, column=0, columnspan=3, sticky="w")
        self.btn_ws = button(row, "Scarica / aggiorna", self._download_wireshark, primary=True, width=150)
        self.btn_ws.pack(side="left")
        button(row, "Rimuovi", self._remove_wireshark, danger=True, width=110).pack(side="left", padx=(theme.GAP, 0))
        c = card("tools", "Npcap · driver di cattura", 1, 1)
        note(c, "L'unico componente che non può stare in una cartella: è un driver, e Windows lo vuole "
                "installato. WebSnex scarica l'installer da npcap.com, ne controlla la firma digitale e lo avvia "
                "solo quando lo chiedi tu; poi segui i suoi passi. Su un PC dove non puoi installarlo, avvia "
                "WebSnex come amministratore: la copia dei pacchetti userà pktmon di Windows.")
        self.np_label = ctk.CTkLabel(c.body, text="", font=f.mono, text_color=theme.TEXT_SOFT, anchor="w",
                                     justify="left")
        self.np_label.grid(row=c._r, column=0, columnspan=3, sticky="ew")
        self.np_bar = ctk.CTkProgressBar(c.body, height=4)
        self.np_bar.set(0)
        self.np_bar.grid(row=c._r + 1, column=0, columnspan=3, sticky="ew", pady=(8, 10))
        self.btn_np = button(c.body, "Scarica e installa Npcap…", self._install_npcap, width=220)
        self.btn_np.grid(row=c._r + 2, column=0, columnspan=3, sticky="w")
        c = card("tools", "Tutto in una cartella", 2, 0, span=2)
        note(c, "WebSnex non installa nulla nel sistema: configurazione, componenti, file temporanei e casi "
                "stanno nella cartella del programma, che si può copiare su un altro PC o su una chiavetta. "
                "I componenti delle prossime funzioni (filmato della sessione) si scaricheranno da questa "
                "scheda, nella stessa cartella 'tools'.")

    def _build_footer(self) -> None:
        footer = ctk.CTkFrame(self, fg_color=theme.BG, corner_radius=0, height=26)
        footer.grid(row=4, column=0, sticky="ew")
        footer.grid_propagate(False)
        footer.grid_columnconfigure(0, weight=1)
        footer.grid_rowconfigure(0, weight=1)
        self.status_label = ctk.CTkLabel(footer, text="Pronto.", font=self.fonts.small,
                                         text_color=theme.TEXT_SOFT, anchor="w")
        self.status_label.grid(row=0, column=0, sticky="ew", padx=(16, 8))
        import platform

        ctk.CTkLabel(footer, text=f"{platform.system()} {platform.release()} ({platform.version()})",
                     font=self.fonts.tiny, text_color=theme.TEXT_DIM).grid(row=0, column=2, sticky="e", padx=(0, 16))
        ctk.CTkLabel(footer, text=CREDITS, font=self.fonts.tiny,
                     text_color=theme.TEXT_DIM).grid(row=0, column=4, sticky="e", padx=(0, 16))

    # ================================================================ helper
    def _show_tab(self, key: str) -> None:
        for k, page in self.pages.items():
            if k == key:
                page.grid(row=1, column=0, sticky="nsew", pady=(theme.GAP, 0))
            else:
                page.grid_remove()
        self.tabbar.select(key)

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
                self.ui_queue.put(("log", (time.strftime("%H:%M:%S") + f"  errore: {e}", "err")))
        threading.Thread(target=wrap, daemon=True).start()

    def _tk_exception(self, exc, val, tb) -> None:
        traceback.print_exception(exc, val, tb)
        self.say(f"errore: {val}", "err")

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
            self.say("Configurazione salvata." if ok else f"Non riesco a scrivere {CONFIG_FILE}",
                     "ok" if ok else "err")
        return ok

    def _cases_dir(self) -> str:
        return self.vars["output_dir"].get().strip() or DEFAULT_CASES_DIR

    def _pick_output(self) -> None:
        d = filedialog.askdirectory(parent=self, title="Cartella dei casi", initialdir=self._cases_dir())
        if d:
            self.vars["output_dir"].set(os.path.normpath(d))

    def _pick_firefox(self) -> None:
        p = filedialog.askopenfilename(parent=self, title="firefox.exe",
                                       filetypes=[("Firefox", "firefox.exe firefox"), ("Tutti i file", "*.*")])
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
        self.c_case.set(case or "da indicare")
        self.c_case.value.configure(text_color=theme.TEXT if case else theme.WARN)
        self.c_operator.set(oper or "da indicare")
        self.c_operator.value.configure(text_color=theme.TEXT if oper else theme.WARN)
        mode = v["proxy_mode"]
        if mode == "nessuno":
            net, color = "diretta", theme.TEXT
        else:
            host = str(v["proxy_host"]).strip() or ("127.0.0.1" if mode == "Tor" else "")
            port = str(v["proxy_port"]).strip() or ("9050" if mode == "Tor" else "")
            good = bool(host) and port.isdigit()
            net, color = (f"{mode} {host}:{port}" if good else f"{mode}: manca host/porta"), (
                theme.ACCENT if good else theme.ERR)
        self.c_net.set(net)
        self.c_net.value.configure(text_color=color)
        self._status("RETE", net, theme.OK if color != theme.ERR else theme.ERR)
        self.c_time.set(self.ntp_text)
        out = self._cases_dir()
        ok = writable(out) if os.path.isdir(out) or not v["output_dir"] else False
        self._status("DISCO", "scrivibile" if ok else "cartella non valida", theme.OK if ok else theme.ERR)

    # ---------------------------------------------------------------- componenti
    def _tool_status(self) -> None:
        card = tools.installed_firefox()
        if card:
            self.tool_label.configure(
                text=f"Firefox {card.get('version', '?')} in {tools.FIREFOX_DIR}\n"
                     f"scaricato {card.get('downloaded_utc', '?')} · sha512 {card.get('installer_sha512', '')[:24]}…",
                text_color=theme.OK)
            self.tool_bar.set(1)
        else:
            self.tool_label.configure(text="non scaricato: il browser forense userà il Firefox installato sul PC",
                                      text_color=theme.WARN)
            self.tool_bar.set(0)

    def _capture_status(self) -> None:
        card = tools.installed_dumpcap()
        if card:
            self.ws_label.configure(text=f"Wireshark {card.get('version', '?')} in tools/wireshark\n"
                                         f"sha256 {card.get('installer_sha256', '')[:24]}…", text_color=theme.OK)
            self.ws_bar.set(1)
        else:
            self.ws_label.configure(text="non scaricato", text_color=theme.WARN)
            self.ws_bar.set(0)
        npcap = tools.npcap_installed()
        self.np_label.configure(text=f"Npcap {npcap} installato su questo PC" if npcap
                                else "non installato su questo PC", text_color=theme.OK if npcap else theme.WARN)
        self.np_bar.set(1 if npcap else 0)
        self.btn_np.configure(text="Scarica e reinstalla Npcap…" if npcap else "Scarica e installa Npcap…")
        engine, why = capture.available()
        self.pcap_label.configure(text=("pronta: " if engine else "non disponibile: ") + why,
                                  text_color=theme.OK if engine == "dumpcap" else theme.WARN)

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
                card, msg, kind = None, f"Scaricamento non riuscito: {e}", "err"

            def done():
                btn.configure(state="normal")
                self._capture_status()
                self.say(msg, kind)
            self.ui(done)
        threading.Thread(target=run, daemon=True).start()

    def _download_wireshark(self) -> None:
        if self.acq and self.acq.running:
            self.say("Chiudi la sessione prima di aggiornare Wireshark.", "err")
            return
        self._tool_job(self.btn_ws, self.ws_label, self.ws_bar, tools.install_wireshark,
                       lambda c: f"Wireshark {c['version']} scaricato e verificato in tools/wireshark.")

    def _remove_wireshark(self) -> None:
        if self.acq and self.acq.running:
            self.say("Chiudi la sessione prima di rimuovere Wireshark.", "err")
            return
        tools.remove_wireshark()
        self._capture_status()
        self.say("Wireshark rimosso da tools/.")

    def _install_npcap(self) -> None:
        def job(progress):
            card = tools.download_npcap(progress)
            tools.run_npcap_installer(card["file"])
            return card
        self._tool_job(self.btn_np, self.np_label, self.np_bar, job,
                       lambda c: f"Installer di Npcap {c['version']} verificato e avviato: segui i suoi passi, poi "
                                 "premi 'Aggiorna lo stato dei componenti'.")

    def _download_firefox(self) -> None:
        if self.acq and self.acq.running:
            self.say("Chiudi la sessione prima di aggiornare il browser.", "err")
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
                msg, kind = f"Firefox {card['version']} scaricato e verificato in tools/firefox.", "ok"
            except Exception as e:  # noqa: BLE001
                msg, kind = f"Scaricamento non riuscito: {e}", "err"

            def done():
                self.btn_tool.configure(state="normal")
                self._tool_status()
                self._detect_firefox()
                self.say(msg, kind)
            self.ui(done)
        threading.Thread(target=run, daemon=True).start()

    def _remove_firefox(self) -> None:
        if self.acq and self.acq.running:
            self.say("Chiudi la sessione prima di rimuovere il browser.", "err")
            return
        tools.remove_firefox()
        self._tool_status()
        self._detect_firefox()
        self.say("Firefox portable rimosso da tools/.")

    def _detect_firefox(self) -> None:
        if hasattr(self, "pcap_label"):
            self._capture_status()
        chosen = self.vars["firefox_path"].get().strip()
        self.ff = firefox.find(chosen)
        if chosen and not os.path.isfile(chosen):
            self.say(f"{chosen} non esiste: uso il Firefox trovato sul PC.", "warn")
        if not self.ff:
            self.c_browser.set("Firefox assente")
            self.c_browser.value.configure(text_color=theme.ERR)
            self.ff_label.configure(text="Firefox non trovato: scaricalo dalla scheda Componenti",
                                    text_color=theme.ERR)
            self._status("GECKO", "non trovato", theme.ERR)
            self._status("CANALE", "—")
            return
        esr = self.ff.is_esr
        self.c_browser.set(f"Firefox {self.ff.version}")
        self.c_browser.value.configure(text_color=theme.TEXT)
        where = "portable, in tools/" if self.ff.portable else "installato sul PC"
        self.ff_label.configure(text=f"{self.ff.path}\n{self.ff.label()} · build {self.ff.build_id} · {where}",
                                text_color=theme.OK if esr else theme.WARN, justify="left")
        self._status("GECKO", f"Firefox {self.ff.version}", theme.OK)
        self._status("CANALE", "ESR" if esr else f"{self.ff.channel or '?'} (consigliato ESR)",
                     theme.OK if esr else theme.WARN)
        self._hint("" if esr else f"Trovato Firefox {self.ff.version} canale '{self.ff.channel}' installato sul PC: "
                                  "funziona, ma per acquisizioni ripetibili scarica Firefox ESR dalla scheda "
                                  "Componenti.")

    def _check_ntp(self) -> None:
        server = self.vars["ntp_server"].get().strip() or "pool.ntp.org"
        self.say(f"Confronto l'ora con {server}…")

        def run():
            try:
                r = ntp.query(server)
                text, detail, color = f"{r['offset']:+.2f} s", (
                    f"{server}: scarto {r['offset']:+.3f} s, ritardo {r['delay'] * 1000:.0f} ms"), (
                    theme.OK if abs(r["offset"]) < 2 else theme.WARN)
            except OSError as e:
                text, detail, color = "non verificata", f"{server}: {e}", theme.ERR

            def show():
                self.ntp_text = text
                self.c_time.set(text)
                self.c_time.value.configure(text_color=color)
                self.ntp_label.configure(text=detail, text_color=color)
                self._status("ORA", text, color)
                self.say("Ora del PC: " + detail, "ok" if color == theme.OK else "warn")
            self.ui(show)
        threading.Thread(target=run, daemon=True).start()

    def _verify_custody(self) -> None:
        p = filedialog.askopenfilename(parent=self, title="Registro di audit", initialdir=self._cases_dir(),
                                       filetypes=[("Registro di audit", "audit.jsonl"), ("JSONL", "*.jsonl")])
        if not p:
            return
        try:
            ok, text = custody.verify(p)
        except (OSError, ValueError) as e:
            ok, text = False, f"non leggibile: {e}"
        self.say(("Registro integro: " if ok else "REGISTRO ALTERATO: ") + text + f"  ({p})", "ok" if ok else "err")

    # ================================================================ report
    def make_report(self) -> None:
        """Report PDF del caso indicato nella scheda Caso (tutte le sue sessioni)."""
        if self.acq and (self.acq.running or (self.acq.custody and not self.acq.custody.closed)):
            self.say("Chiudi e sigilla la sessione prima di creare il report.", "err")
            return
        self._collect()
        s = Settings(**self.settings.as_dict())
        if not s.case_number:
            self._show_tab("case")
            self.say("Indica il numero del caso di cui vuoi il report.", "err")
            return
        case_root = os.path.join(os.path.normpath(s.output_dir or DEFAULT_CASES_DIR), _safe(s.case_number))
        if not os.path.isfile(os.path.join(case_root, "audit.jsonl")):
            self.say(f"Il caso {s.case_number} non ha ancora sessioni: nessun registro in {case_root}", "err")
            return
        self.btn_report.configure(state="disabled")

        def run():
            try:
                pdf, _html = report.build(case_root, s, lambda t: self.ui(lambda: self.say("Report: " + t)))
                msg, kind = f"Report creato: {pdf}", "ok"
            except Exception as e:  # noqa: BLE001
                pdf, msg, kind = "", f"Report non riuscito: {e}", "err"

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
    def _toggle_session(self) -> None:
        if self.acq and self.acq.running:
            self.run_bg(self.acq.stop)
            return
        if self.acq and not self.acq.stopping and self.session and self.session.winfo_exists() \
                and not self.session._done:
            return                                    # avvio in corso
        self._collect()
        s = self.settings
        missing = [n for n, v in (("numero del caso", s.case_number), ("operatore", s.operator_name)) if not v]
        if missing:
            self._show_tab("case")
            self.say("Prima di aprire il browser indica: " + ", ".join(missing) + ".", "err")
            return
        if s.proxy_mode in ("HTTP", "SOCKS5") and not (s.proxy_host and s.proxy_port.isdigit()):
            self._show_tab("net")
            self.say(f"Uscita {s.proxy_mode}: indica host e porta del proxy.", "err")
            return
        if not firefox.find(s.firefox_path):
            self._show_tab("tools")
            self.say("Firefox non trovato: scaricalo dalla scheda Componenti.", "err")
            return
        if not writable(s.output_dir or DEFAULT_CASES_DIR):
            self._show_tab("output")
            self.say("La cartella dei casi non è scrivibile.", "err")
            return
        self._save(quiet=True)
        if self.session and self.session.winfo_exists():
            self.session.destroy()
        self.acq = Acquisition(Settings(**s.as_dict()), lambda kind, payload: self.ui_queue.put((kind, payload)))
        self.session = SessionWindow(self, self.acq)
        self.btn_start.configure(state="disabled")
        self._show_state("Avvio del browser…", theme.WARN)
        acq = self.acq

        def start():
            try:
                acq.start()
            except Exception as e:  # noqa: BLE001
                self.ui_queue.put(("log", (time.strftime("%H:%M:%S") + f"  avvio non riuscito: {e}", "err")))
                if acq.custody and not acq.stopping:
                    acq.stop(f"avvio non riuscito: {e}")
                else:
                    self.ui_queue.put(("state", "failed"))
        threading.Thread(target=start, daemon=True).start()

    def _show_state(self, text: str, color: str) -> None:
        self.state_dot.configure(text_color=color)
        self.state_label.configure(text=text, text_color=theme.TEXT if color == theme.OK else theme.TEXT_SOFT)

    def _session_state(self, state: str) -> None:
        if self.session and self.session.winfo_exists():
            self.session.set_state(state)
        if state == "running":
            self._show_state("Acquisizione in corso", theme.OK)
            self.btn_start.configure(state="normal", text="■  Chiudi e sigilla", fg_color="transparent",
                                     hover_color=theme.HOVER, border_width=1, border_color=theme.ERR,
                                     text_color=theme.ERR)
        elif state == "stopping":
            self._show_state("Chiusura…", theme.WARN)
            self.btn_start.configure(state="disabled")
        else:
            self._show_state("Browser fermo", theme.TEXT_FAINT)
            self.btn_start.configure(state="normal", text="▶  Apri browser forense", fg_color=theme.BTN,
                                     hover_color=theme.BTN_HOVER, border_width=0, text_color=theme.BTN_TEXT)
            if state == "stopped" and self.acq and self.settings.open_folder_at_end:
                self.open_dir(self.acq.case_dir)

    def session_closed(self) -> None:
        self.session = None

    def _on_close(self) -> None:
        """Chiusura: un'acquisizione aperta viene prima sigillata."""
        acq = self.acq
        if acq and acq.custody and (acq.running or not acq.stopping) and not getattr(self, "_closing", False) \
                and (acq.running or (self.session and not self.session._done)):
            self._closing = True
            self.say("Sigillo l'acquisizione prima di chiudere…", "warn")
            self.settings.open_folder_at_end = False

            def stop():
                try:
                    acq.stop("programma chiuso dall'operatore")
                finally:
                    self.ui(self.destroy)
            threading.Thread(target=stop, daemon=True).start()
            return
        self._save(quiet=True)
        self.destroy()


def main(argv=None) -> int:
    App().mainloop()
    return 0
