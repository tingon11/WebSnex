# WebSnex — Firefox.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Trova Firefox, prepara un profilo isolato e lo avvia con WebDriver BiDi attivo.

Il browser forense e' Firefox (motore Gecko), preferibilmente ESR: versione
stabile per circa un anno, comportamento riproducibile e documentabile. Il
controllo passa da WebDriver BiDi, integrato in Firefox: niente geckodriver.
"""
from __future__ import annotations

import configparser
import os
import re
import shutil
import socket
import subprocess
import sys
from dataclasses import dataclass

from .settings import Settings


@dataclass
class FirefoxInfo:
    path: str
    version: str = ""
    channel: str = ""            # esr, release, beta...
    build_id: str = ""

    @property
    def portable(self) -> bool:
        from .tools import FIREFOX_EXE

        return os.path.normcase(os.path.abspath(self.path)) == os.path.normcase(os.path.abspath(FIREFOX_EXE))

    @property
    def is_esr(self) -> bool:
        return self.channel == "esr" or self.version.lower().endswith("esr")

    def label(self) -> str:
        return f"Firefox {self.version} · {self.channel or '?'}"


def _candidates() -> list[str]:
    from .tools import FIREFOX_EXE

    out = [FIREFOX_EXE]                    # prima il Firefox ESR portable in tools/, poi quelli installati
    for env in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        base = os.environ.get(env)
        if base:
            for name in ("Mozilla Firefox ESR", "Mozilla Firefox", "Firefox ESR"):
                out.append(os.path.join(base, name, "firefox.exe"))
    if sys.platform == "win32":
        try:
            import winreg

            for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
                try:
                    with winreg.OpenKey(hive, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\firefox.exe") as k:
                        out.append(winreg.QueryValue(k, None))
                except OSError:
                    pass
        except ImportError:
            pass
    else:
        for name in ("firefox-esr", "firefox"):
            found = shutil.which(name)
            if found:
                out.append(found)
    return out


def describe(path: str) -> FirefoxInfo:
    info = FirefoxInfo(path=path)
    folder = os.path.dirname(os.path.realpath(path))
    ini = configparser.ConfigParser()
    try:
        ini.read(os.path.join(folder, "application.ini"), encoding="utf-8")
        info.version = ini.get("App", "Version", fallback="")
        info.build_id = ini.get("App", "BuildID", fallback="")
    except configparser.Error:
        pass
    try:
        with open(os.path.join(folder, "defaults", "pref", "channel-prefs.js"), encoding="utf-8") as f:
            m = re.search(r'app\.update\.channel"\s*,\s*"([^"]+)"', f.read())
            if m:
                info.channel = m.group(1)
    except OSError:
        pass
    return info


def find(preferred: str = "") -> FirefoxInfo | None:
    """Il percorso scelto in Config se valido, altrimenti il primo Firefox trovato (ESR prima)."""
    if preferred and os.path.isfile(preferred):
        return describe(preferred)
    found = [describe(p) for p in dict.fromkeys(_candidates()) if p and os.path.isfile(p)]
    if found and found[0].portable:
        return found[0]
    found.sort(key=lambda i: not i.is_esr)
    return found[0] if found else None


def _pref(name: str, value) -> str:
    if isinstance(value, bool):
        v = "true" if value else "false"
    elif isinstance(value, int):
        v = str(value)
    else:
        v = '"' + str(value).replace("\\", "\\\\").replace('"', '\\"') + '"'
    return f'user_pref("{name}", {v});\n'


def write_profile(profile_dir: str, s: Settings, download_dir: str = "", relay_port: int = 0, doh: str = "",
                  doh_bootstrap: str = "") -> dict:
    """Profilo isolato: niente telemetria, aggiornamenti, primo avvio, sincronizzazione; proxy da Config.
    Restituisce le preferenze impostate (vanno nel registro di audit)."""
    os.makedirs(profile_dir, exist_ok=True)
    prefs: dict = {
        # nessun contatto non richiesto con Mozilla durante l'acquisizione
        "datareporting.policy.dataSubmissionEnabled": False,
        "datareporting.healthreport.uploadEnabled": False,
        "toolkit.telemetry.enabled": False,
        "toolkit.telemetry.unified": False,
        "app.shield.optoutstudies.enabled": False,
        "app.normandy.enabled": False,
        "app.update.auto": False,
        "app.update.enabled": False,
        "extensions.update.enabled": False,
        "browser.discovery.enabled": False,
        "browser.newtabpage.activity-stream.feeds.telemetry": False,
        "browser.newtabpage.activity-stream.telemetry": False,
        "browser.ping-centre.telemetry": False,
        "identity.fxaccounts.enabled": False,
        "network.captive-portal-service.enabled": False,
        "network.connectivity-service.enabled": False,
        "browser.safebrowsing.downloads.remote.enabled": False,
        "extensions.pocket.enabled": False,
        # avvio pulito
        # niente connessioni di sua iniziativa: anticipate, di servizio, di aggiornamento delle liste
        "network.prefetch-next": False,
        "network.dns.disablePrefetch": True,
        "network.predictor.enabled": False,
        "network.http.speculative-parallel-limit": 0,
        "browser.urlbar.speculativeConnect.enabled": False,
        "browser.places.speculativeConnect.enabled": False,
        "browser.search.update": False,
        "browser.search.suggest.enabled": False,
        "browser.region.update.enabled": False,
        "browser.region.network.url": "",
        "extensions.getAddons.cache.enabled": False,
        "extensions.systemAddon.update.enabled": False,
        "dom.push.enabled": False,
        "dom.push.connection.enabled": False,
        "browser.safebrowsing.malware.enabled": False,     # la pagina va vista com'e', senza avvisi interposti
        "browser.safebrowsing.phishing.enabled": False,
        "browser.safebrowsing.blockedURIs.enabled": False,
        "browser.newtabpage.activity-stream.feeds.section.topstories": False,
        "browser.newtabpage.activity-stream.showSponsored": False,
        "browser.newtabpage.activity-stream.showSponsoredTopSites": False,
        "browser.topsites.contile.enabled": False,
        "services.settings.server": "data:,#remote-settings-dummy/v1",   # niente sincronizzazione delle liste Mozilla
        "media.gmp-gmpopenh264.autoupdate": False,
        "media.gmp-manager.url": "",
        "browser.shell.checkDefaultBrowser": False,
        "browser.startup.homepage_override.mstone": "ignore",
        "startup.homepage_welcome_url": "",
        "startup.homepage_welcome_url.additional": "",
        "browser.aboutwelcome.enabled": False,
        "trailhead.firstrun.didSeeAboutWelcome": True,
        "browser.startup.page": 0,
        "browser.sessionstore.resume_from_crash": False,
        "browser.tabs.warnOnClose": False,
        "datareporting.policy.firstRunURL": "",
        "intl.accept_languages": s.accept_language,
        # le risposte JSON si vedono come sono arrivate, non nel visualizzatore di Firefox
        "devtools.jsonview.enabled": False,
    }
    if download_dir:
        # i file scaricati finiscono nella cartella della sessione, dove ricevono subito la loro impronta
        prefs.update({"browser.download.useDownloadDir": True, "browser.download.folderList": 2,
                      "browser.download.dir": download_dir, "browser.download.always_ask_before_handling_new_types": False,
                      "browser.download.manager.addToRecentDocs": False,
                      "browser.download.alwaysOpenPanel": False})
    else:
        prefs["browser.download.useDownloadDir"] = False
    if s.disable_cache:
        prefs["browser.cache.disk.enable"] = False
    if relay_port:
        # copia dei pacchetti attiva: il browser esce SOLO dal relay di WebSnex (che inoltra all'eventuale proxy
        # scelto in Config); i nomi li risolve il relay, niente UDP diretto (HTTP/3, WebRTC), niente DNS-over-HTTPS
        prefs.update({
            "network.proxy.type": 1, "network.proxy.socks": "127.0.0.1", "network.proxy.socks_port": relay_port,
            "network.proxy.socks_version": 5, "network.proxy.socks_remote_dns": True,
            "network.proxy.no_proxies_on": "", "network.proxy.allow_hijacking_localhost": True,
            "network.proxy.failover_direct": False, "network.trr.mode": 5, "network.http.http3.enable": False,
            "media.peerconnection.ice.proxy_only": True, "media.peerconnection.enabled": False,
            "network.dns.disableIPv6": False,
        })
        with open(os.path.join(profile_dir, "user.js"), "w", encoding="utf-8") as f:
            f.write("// WebSnex: profilo forense isolato (uscita dal relay locale)\n")
            for k, v in prefs.items():
                f.write(_pref(k, v))
        return prefs
    mode = (s.proxy_mode or "").upper()
    host, port_text = s.proxy_host, str(s.proxy_port)
    if mode == "TOR":                      # Tor = SOCKS5 locale con DNS dal proxy (predefinito 127.0.0.1:9050)
        mode, host, port_text = "SOCKS5", host or "127.0.0.1", port_text if port_text.isdigit() else "9050"
    if mode in ("HTTP", "SOCKS5") and host and port_text.isdigit():
        port = int(port_text)
        prefs["network.proxy.type"] = 1
        if mode == "HTTP":
            prefs.update({"network.proxy.http": host, "network.proxy.http_port": port,
                          "network.proxy.ssl": host, "network.proxy.ssl_port": port})
        else:
            prefs.update({"network.proxy.socks": host, "network.proxy.socks_port": port,
                          "network.proxy.socks_version": 5,
                          "network.proxy.socks_remote_dns": bool(s.proxy_remote_dns) or s.proxy_mode == "Tor"})
        prefs["network.proxy.no_proxies_on"] = ""
        prefs["network.proxy.allow_hijacking_localhost"] = False
    else:
        prefs["network.proxy.type"] = 0
        if doh:                            # uscita diretta con un DNS scelto in Config: DNS-over-HTTPS del fornitore
            prefs.update({"network.trr.mode": 3, "network.trr.uri": doh, "network.trr.custom_uri": doh,
                          "network.trr.bootstrapAddr": doh_bootstrap, "network.trr.confirmationNS": "skip"})
    with open(os.path.join(profile_dir, "user.js"), "w", encoding="utf-8") as f:
        f.write("// WebSnex: profilo forense isolato\n")
        for k, v in prefs.items():
            f.write(_pref(k, v))
    return prefs


def upstream(s: Settings) -> tuple[str, str, int] | None:
    """Il proxy scelto in Config come ('HTTP'|'SOCKS5', host, porta); None = uscita diretta."""
    mode = (s.proxy_mode or "").upper()
    host, port = s.proxy_host, str(s.proxy_port)
    if mode == "TOR":
        mode, host, port = "SOCKS5", host or "127.0.0.1", port if port.isdigit() else "9050"
    if mode in ("HTTP", "SOCKS5") and host and port.isdigit():
        return mode, host, int(port)
    return None


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def launch(info: FirefoxInfo, profile_dir: str, port: int, s: Settings, headless: bool = False,
           tls_keys: str = "") -> subprocess.Popen:
    args = [info.path, "--profile", profile_dir, "--no-remote", "--new-instance",
            "--remote-debugging-port", str(port)]
    if str(s.window_width).isdigit() and str(s.window_height).isdigit():
        args += ["--width", str(s.window_width), "--height", str(s.window_height)]
    if headless:
        args.append("--headless")
    args.append("about:blank")
    # MOZ_REMOTE_SETTINGS_DEVTOOLS: senza, Firefox ignora la preferenza che spegne la sincronizzazione delle liste
    env = dict(os.environ, MOZ_CRASHREPORTER_DISABLE="1", MOZ_LEGACY_PROFILES="1", MOZ_REMOTE_SETTINGS_DEVTOOLS="1")
    env.pop("SSLKEYLOGFILE", None)
    if tls_keys:                           # Firefox scrive qui le chiavi delle connessioni TLS (formato NSS)
        env["SSLKEYLOGFILE"] = tls_keys
    return subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
