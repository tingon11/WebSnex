# WebSnex — cattura dei pacchetti.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Copia dei pacchetti del SOLO browser forense in un file pcapng, con pktmon di Windows.

Il browser esce in rete attraverso il relay di WebSnex (relay.py), che usa porte locali riservate e annota
ogni connessione. pktmon (Packet Monitor, incluso in Windows 10 2004 e successivi e in Windows 11: nessun
driver o programma di terze parti) registra i pacchetti di UNA sola scheda di rete, quella da cui il PC esce
in Internet, interi (--pkt-size 0: senza, pktmon tiene solo i primi 128 byte). Alla chiusura pktmon converte
la sua registrazione (ETL) in pcapng (pktmon etl2pcap, sullo stesso componente: niente doppioni dei livelli
della rete) e WebSnex tiene soltanto i pacchetti delle connessioni annotate dal relay (porta locale +
indirizzo e porta di destinazione). I file temporanei vengono eliminati: nel fascicolo non entra mai un
pacchetto di un altro programma.

pktmon richiede i diritti di amministratore. Se WebSnex non li ha, all'avvio della cattura Windows chiede
la conferma (UAC) per un piccolo script PowerShell che avvia e ferma pktmon: il browser e il resto di
WebSnex continuano a girare come utente normale.

    cap = capture.Capture(folder, adapter)        # RuntimeError se pktmon non parte
    path = cap.stop(relay.flows)                  # file pcapng ripulito, da sigillare con l'impronta
"""
from __future__ import annotations

import ipaddress
import json
import os
import platform
import shutil
import struct
import subprocess
import sys
import time
from datetime import datetime, timezone

from . import __version__
from .custody import file_hashes
from .paths import WORK_DIR
from .relay import PORT_FIRST, PORT_LAST
from .i18n import tr

_NO_WINDOW = 0x08000000
MIN_BUILD = 19041                    # Windows 10 2004: primo con pktmon etl2pcap
PKTMON_EXE = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "System32", "PktMon.exe")
START_TIMEOUT = 180                  # secondi per accettare la richiesta UAC e avviare pktmon
STOP_TIMEOUT = 3600                  # secondi per fermare pktmon e convertire la registrazione


def is_admin() -> bool:
    if sys.platform != "win32":
        return False
    try:
        import ctypes

        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except (OSError, AttributeError):
        return False


def _build() -> int:
    try:
        return int(platform.version().split(".")[2])
    except (IndexError, ValueError):
        return 0


def available() -> tuple[bool, str]:
    """(si puo' catturare, spiegazione)."""
    if sys.platform != "win32":
        return False, tr("la copia dei pacchetti è disponibile su Windows")
    if not os.path.isfile(PKTMON_EXE):
        return False, tr("pktmon non trovato in System32: serve Windows 10 versione 2004 o successiva")
    if 0 < _build() < MIN_BUILD:
        return False, tr("Windows build {x}: pktmon converte in pcapng da Windows 10 2004 (build {MIN_BUILD})", x=_build(), MIN_BUILD=MIN_BUILD)
    admin = tr("WebSnex ha già i diritti di amministratore") if is_admin() else \
        tr("all'avvio Windows chiederà la conferma dell'amministratore")
    return True, tr("pktmon di Windows, solo il traffico del browser forense · {admin}", admin=admin)


# ====================================================================== script che pilota pktmon
# Gira con i diritti di amministratore. Parametri in params.json, stato in status.json (scritto in modo
# atomico), fine della cattura quando compare stop.flag oppure quando WebSnex non c'e' piu'.
_HELPER = r"""
param([string]$Dir)
$ErrorActionPreference = 'Continue'
$p = Get-Content -LiteralPath (Join-Path $Dir 'params.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$status = Join-Path $Dir 'status.json'
function Put($obj) {
  $tmp = "$status.tmp"
  ($obj | ConvertTo-Json -Depth 5) | Set-Content -LiteralPath $tmp -Encoding UTF8
  Move-Item -LiteralPath $tmp -Destination $status -Force
}
function Pk([string[]]$a) {
  $o = & $p.pktmon @a 2>&1 | Out-String
  return @{ code = $LASTEXITCODE; out = $o.Trim() }
}
try {
  $list = Pk @('list')
  $comp = $null; $name = ''; $byMac = @()
  foreach ($line in ($list.out -split "`r?`n")) {
    if ($line -match '^\s*(\d+)\s+((?:[0-9A-Fa-f]{2}-){5}[0-9A-Fa-f]{2})?\s*(\S.*?)\s*$') {
      $id = [int]$Matches[1]; $mac = $Matches[2]; $n = $Matches[3]
      if ($p.desc -and $n -eq $p.desc) { $comp = $id; $name = $n; break }
      if ($p.mac -and $mac -and $mac -ieq $p.mac) { $byMac += ,@($id, $n) }
    }
  }
  if ($null -eq $comp -and $byMac.Count -eq 1) { $comp = $byMac[0][0]; $name = $byMac[0][1] }
  if ($null -eq $comp) {
    Put @{ state = 'error'; step = 'list'; out = "scheda '$($p.desc)' ($($p.mac)) non trovata fra i componenti di pktmon:`n$($list.out)" }
    exit 1
  }
  $filters = Pk @('filter', 'list')
  foreach ($line in ($filters.out -split "`r?`n")) {
    if ($line -match '^\s*\d+\s+\S') {
      Put @{ state = 'error'; step = 'filter'; out = "sul PC ci sono filtri di pktmon impostati da altri, che toglierebbero pacchetti alla copia: elencali con 'pktmon filter list' e, se non servono, rimuovili con 'pktmon filter remove'.`n$($filters.out)" }
      exit 1
    }
  }
  $etl = Join-Path $Dir 'raw.etl'
  $start = Pk @('start', '--capture', '--comp', "$comp", '--pkt-size', '0', '--file-name', $etl,
                '--file-size', '1024', '--log-mode', 'multi-file')
  if ($start.code -ne 0) {
    Put @{ state = 'error'; step = 'start'; code = $start.code; out = $start.out }
    exit 1
  }
  $ver = ''
  try { $ver = (Get-Item -LiteralPath $p.pktmon).VersionInfo.ProductVersion } catch {}
  Put @{ state = 'started'; component_id = $comp; component = $name; pktmon_version = $ver; start = $start.out }
  $flag = Join-Path $Dir 'stop.flag'
  $orphan = $false
  while (-not (Test-Path -LiteralPath $flag)) {
    Start-Sleep -Milliseconds 300
    if (-not (Get-Process -Id $p.parent_pid -ErrorAction SilentlyContinue)) { $orphan = $true; break }
  }
  $stop = Pk @('stop')
  $files = @()
  Get-ChildItem -LiteralPath $Dir -Filter '*.etl' | Sort-Object CreationTimeUtc, Name | ForEach-Object {
    $out = $_.FullName + '.pcapng'
    $r = Pk @('etl2pcap', $_.FullName, '--out', $out, '--component-id', "$comp")
    $files += ,@{ etl = $_.Name; pcapng = (Split-Path -Leaf $out); code = $r.code; out = $r.out }
  }
  Put @{ state = 'done'; component_id = $comp; component = $name; pktmon_version = $ver; orphan = $orphan;
         stop_code = $stop.code; stop = $stop.out; files = $files }
} catch {
  try { & $p.pktmon stop *> $null } catch {}
  Put @{ state = 'error'; step = 'script'; out = $_.ToString() }
  exit 1
}
"""


class _Elevated:
    """Processo avviato con ShellExecuteEx 'runas' (richiesta UAC), con poll() e wait() come Popen."""

    def __init__(self, exe: str, params: str) -> None:
        import ctypes
        from ctypes import wintypes

        class SEI(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("fMask", ctypes.c_ulong), ("hwnd", wintypes.HWND),
                        ("lpVerb", wintypes.LPCWSTR), ("lpFile", wintypes.LPCWSTR),
                        ("lpParameters", wintypes.LPCWSTR), ("lpDirectory", wintypes.LPCWSTR),
                        ("nShow", ctypes.c_int), ("hInstApp", wintypes.HINSTANCE), ("lpIDList", ctypes.c_void_p),
                        ("lpClass", wintypes.LPCWSTR), ("hkeyClass", wintypes.HKEY), ("dwHotKey", wintypes.DWORD),
                        ("hIconOrMonitor", wintypes.HANDLE), ("hProcess", wintypes.HANDLE)]

        self._k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        shell32 = ctypes.WinDLL("shell32", use_last_error=True)
        shell32.ShellExecuteExW.argtypes = [ctypes.POINTER(SEI)]
        shell32.ShellExecuteExW.restype = wintypes.BOOL
        self._k32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        self._k32.WaitForSingleObject.restype = wintypes.DWORD
        self._k32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        self._k32.CloseHandle.argtypes = [wintypes.HANDLE]
        sei = SEI(cbSize=ctypes.sizeof(SEI), fMask=0x40 | 0x100,   # NOCLOSEPROCESS | NOASYNC
                  lpVerb="runas", lpFile=exe, lpParameters=params, nShow=0)
        if not shell32.ShellExecuteExW(ctypes.byref(sei)) or not sei.hProcess:
            err = ctypes.get_last_error()
            if err == 1223:
                raise RuntimeError(tr("la richiesta dei diritti di amministratore è stata rifiutata"))
            raise RuntimeError(tr("avvio con i diritti di amministratore non riuscito (errore {err})", err=err))
        self._h = sei.hProcess
        self._wintypes = wintypes
        self._ctypes = ctypes
        self.returncode: int | None = None

    def poll(self) -> int | None:
        if self.returncode is None and self._k32.WaitForSingleObject(self._h, 0) == 0:
            code = self._wintypes.DWORD()
            self._k32.GetExitCodeProcess(self._h, self._ctypes.byref(code))
            self.returncode = int(code.value)
            self._k32.CloseHandle(self._h)
        return self.returncode

    def wait(self, timeout: float) -> int | None:
        end = time.monotonic() + timeout
        while self.poll() is None and time.monotonic() < end:
            time.sleep(0.3)
        return self.returncode


class Capture:
    def __init__(self, folder: str, adapter: dict) -> None:
        """adapter: da relay.network_facts() (interface, description, mac)."""
        ok, why = available()
        if not ok:
            raise RuntimeError(why)
        if not adapter.get("description") and not adapter.get("mac"):
            raise RuntimeError(tr("scheda di rete di uscita non individuata"))
        self.path = os.path.join(folder, "capture.pcapng")
        os.makedirs(folder, exist_ok=True)
        # la registrazione grezza (tutta la scheda) sta fra i temporanei e viene eliminata
        self.raw_dir = os.path.join(WORK_DIR, f"pktmon-{os.getpid()}-{int(time.time())}")
        os.makedirs(self.raw_dir)
        self._status_file = os.path.join(self.raw_dir, "status.json")
        with open(os.path.join(self.raw_dir, "params.json"), "w", encoding="utf-8") as f:
            json.dump({"pktmon": PKTMON_EXE, "desc": adapter.get("description", ""), "mac": adapter.get("mac", ""),
                       "parent_pid": os.getpid()}, f)
        script = os.path.join(self.raw_dir, "pktmon-helper.ps1")
        with open(script, "w", encoding="utf-8-sig") as f:
            f.write(_HELPER)
        pktmon_hash = file_hashes(PKTMON_EXE).get("sha256", "")
        self.info = {"engine": "pktmon", "windows": f"{platform.release()} build {platform.version()}",
                     "pktmon_sha256": pktmon_hash, "interface": adapter.get("interface") or "?",
                     "adapter": adapter.get("description", ""), "mac": adapter.get("mac", ""),
                     "packet_size": tr("pacchetti interi (--pkt-size 0)"),
                     "elevation": tr("WebSnex già amministratore") if is_admin() else tr("conferma UAC per pktmon")}
        ps = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "System32", "WindowsPowerShell", "v1.0",
                          "powershell.exe")
        args = ["-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden",
                "-File", script, "-Dir", self.raw_dir]
        try:
            if is_admin():
                self.proc = subprocess.Popen([ps] + args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                             creationflags=_NO_WINDOW)
            else:
                self.proc = _Elevated(ps, subprocess.list2cmdline(args))
            st = self._wait_state(("started", "error"), START_TIMEOUT)
            if st.get("state") != "started":
                raise RuntimeError(tr("pktmon non è partito: ") + _short(st.get("out") or st.get("step") or
                                                                     tr("nessuna risposta dallo script")))
        except Exception:
            self._abort()
            raise
        self.info.update(component_id=st.get("component_id"), component=st.get("component", ""),
                         pktmon_version=st.get("pktmon_version", ""))

    def _read_status(self) -> dict:
        try:
            with open(self._status_file, encoding="utf-8-sig") as f:
                return json.load(f)
        except (OSError, ValueError):
            return {}

    def _wait_state(self, states: tuple[str, ...], timeout: float) -> dict:
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            st = self._read_status()
            if st.get("state") in states:
                return st
            if self.proc.poll() is not None:
                time.sleep(0.5)
                return self._read_status()
            time.sleep(0.3)
        return self._read_status()

    def _abort(self) -> None:
        """Avvio fallito: lo script (se c'e') si ferma da solo vedendo stop.flag; i temporanei vanno via."""
        try:
            open(os.path.join(self.raw_dir, "stop.flag"), "w").close()
            if getattr(self, "proc", None) is not None:
                self.proc.wait(30)
        except OSError:
            pass
        shutil.rmtree(self.raw_dir, ignore_errors=True)

    def stop(self, flows: list[tuple[str, str, int, int]]) -> str:
        """Ferma pktmon, converte in pcapng e lascia nel fascicolo solo i pacchetti delle connessioni annotate
        dal relay. flows: (tcp|udp, indirizzo remoto, porta remota, porta locale)."""
        time.sleep(1.5)        # browser e relay sono gia' chiusi: gli ultimi pacchetti arrivano nella registrazione
        try:
            open(os.path.join(self.raw_dir, "stop.flag"), "w").close()
            if isinstance(self.proc, subprocess.Popen):
                try:
                    self.proc.wait(STOP_TIMEOUT)
                except subprocess.TimeoutExpired:
                    pass
            else:
                self.proc.wait(STOP_TIMEOUT)
            st = self._read_status()
            if st.get("state") != "done":
                raise RuntimeError(tr("pktmon non si è chiuso correttamente: ") + _short(st.get("out") or tr("nessuna "
                                   "risposta dallo script (prova 'pktmon stop' da un prompt di amministratore)")))
            if st.get("stop_code"):
                self.info["pktmon_stop_note"] = _short(st.get("stop", ""))
            parts = []
            for f in st.get("files") or []:
                p = os.path.join(self.raw_dir, f.get("pcapng", ""))
                if f.get("code") or not os.path.isfile(p):
                    raise RuntimeError(tr("conversione in pcapng non riuscita ({etl}): {out}", etl=f.get('etl'), out=_short(f.get('out'))))
                parts.append(p)
            if not parts:
                raise RuntimeError(tr("pktmon non ha prodotto nessuna registrazione"))
            stats = keep_only(parts, self.path, flows)
            self.info.update(inspect(self.path))
            self.info.update(flows=len(set(flows)), packets_on_adapter=stats["read"],
                             foreign_packets_discarded=stats["read"] - stats["kept"],
                             etl_files=len(parts), filter_stats=stats["diagnostics"], converted_with="pktmon etl2pcap --component-id "
                             f"{st.get('component_id')}")
        finally:
            shutil.rmtree(self.raw_dir, ignore_errors=True)
        return self.path if os.path.isfile(self.path) else ""


def _short(text, n: int = 400) -> str:
    text = " ".join(str(text or "").split())
    return text if len(text) <= n else "…" + text[-n:]


# ====================================================================== pcapng: lettura, filtro, scrittura
_SHB, _IDB, _EPB, _SPB = 0x0A0D0D0A, 1, 6, 3


def _pad(n: int) -> int:
    return (4 - n % 4) % 4


def _blocks(path: str):
    """Blocchi di un file pcapng: (endianness, tipo, corpo). Gestisce piu' sezioni."""
    end = "<"
    with open(path, "rb") as f:
        while True:
            head = f.read(8)
            if not head:
                return
            if len(head) < 8:
                raise ValueError(tr("pcapng troncato"))
            if struct.unpack("<I", head[:4])[0] == _SHB:
                magic = f.read(4)
                end = "<" if magic == b"\x4d\x3c\x2b\x1a" else ">" if magic == b"\x1a\x2b\x3c\x4d" else ""
                if not end:
                    raise ValueError(tr("pcapng non valido (byte-order magic)"))
                length = struct.unpack(end + "I", head[4:])[0]
                body = magic + f.read(length - 16)
                f.read(4)
                yield end, _SHB, body
                continue
            btype, length = struct.unpack(end + "II", head)
            if length < 12 or length % 4:
                raise ValueError(tr("pcapng non valido (lunghezza di blocco)"))
            body = f.read(length - 12)
            trail = f.read(4)
            if len(body) != length - 12 or len(trail) != 4:
                raise ValueError(tr("pcapng troncato"))
            yield end, btype, body


def _tsresol(options: bytes, end: str) -> float:
    pos = 0
    while pos + 4 <= len(options):
        code, ln = struct.unpack(end + "HH", options[pos:pos + 4])
        if code == 0:
            break
        if code == 9 and ln >= 1:
            v = options[pos + 4]
            return 2.0 ** -(v & 0x7F) if v & 0x80 else 10.0 ** -v
        pos += 4 + ln + _pad(ln)
    return 1e-6


def _tsresol_option(options: bytes, end: str) -> bytes:
    """L'opzione if_tsresol cosi' com'e' (per riscrivere in little-endian un'interfaccia big-endian)."""
    pos = 0
    while pos + 4 <= len(options):
        code, ln = struct.unpack(end + "HH", options[pos:pos + 4])
        if code == 0:
            break
        if code == 9 and ln >= 1:
            return _option(9, options[pos + 4:pos + 5])
        pos += 4 + ln + _pad(ln)
    return b""


def _ieee80211(data: bytes, pos: int = 0) -> int | None:
    """Inizio del pacchetto IP in un frame dati 802.11 (header + LLC/SNAP), None se non e' IP."""
    fc, flags = data[pos], data[pos + 1]
    if (fc >> 2) & 3 != 2 or (fc >> 4) & 4:                     # non dati, o dati senza contenuto (null)
        return None
    hdr = pos + 24 + (6 if flags & 3 == 3 else 0)
    if (fc >> 4) & 8:                                           # QoS (+ HT control con il bit order)
        hdr += 2 + (4 if flags & 0x80 else 0)
    if data[hdr:hdr + 3] != b"\xaa\xaa\x03":
        return None
    return hdr + 8 if struct.unpack("!H", data[hdr + 6:hdr + 8])[0] in (0x0800, 0x86DD) else None


def _ip_start(linktype: int, data: bytes) -> int | None:
    """Dove comincia il pacchetto IP, secondo il tipo di collegamento dell'interfaccia."""
    if linktype == 1:                                           # Ethernet (con eventuali VLAN)
        pos, etype = 14, struct.unpack("!H", data[12:14])[0]
        while etype in (0x8100, 0x88A8, 0x9100):
            etype = struct.unpack("!H", data[pos + 2:pos + 4])[0]
            pos += 4
        return pos if etype in (0x0800, 0x86DD) else None
    if linktype in (101, 12, 14, 228, 229):                     # IP grezzo
        return 0
    if linktype == 0:                                           # loopback/null
        return 4
    if linktype == 105:                                         # 802.11 (schede Wi-Fi)
        return _ieee80211(data)
    if linktype == 127:                                         # 802.11 con radiotap
        return _ieee80211(data, struct.unpack("<H", data[2:4])[0])
    return None


def _effective_linktype(linktype: int, data: bytes) -> int:
    """pktmon sulle schede Wi-Fi dichiara Ethernet (1) ma registra frame 802.11 (dati QoS + LLC/SNAP):
    in quel caso il file in uscita dichiara 802.11 (105), cosi' Wireshark lo legge correttamente."""
    if linktype != 1:
        return linktype
    try:
        pos = _ip_start(1, data)
        if pos is not None and pos < len(data) and _looks_ip(data, pos):
            return 1
        pos = _ieee80211(data)
        if pos is not None and pos < len(data) and _looks_ip(data, pos):
            return 105
    except (IndexError, struct.error):
        pass
    return 1


def _looks_ip(data: bytes, pos: int) -> bool:
    """Un header IP plausibile in pos: IPv4 con checksum giusta (o nulla, per i pacchetti in uscita con la
    checksum calcolata dalla scheda), IPv6 con lunghezza coerente."""
    ver = data[pos] >> 4
    if ver == 4:
        ihl = (data[pos] & 0x0F) * 4
        if ihl < 20 or len(data) < pos + ihl:
            return False
        total = struct.unpack("!H", data[pos + 2:pos + 4])[0]
        if total < ihl or total > len(data) - pos:
            return False
        if data[pos + 10:pos + 12] == b"\0\0":             # in uscita: checksum lasciata alla scheda (offload)
            return data[pos + 9] in (1, 2, 6, 17, 58) and (data[pos + 6] & 0x80) == 0
        csum = sum(struct.unpack("!%dH" % (ihl // 2), data[pos:pos + ihl]))
        while csum >> 16:
            csum = (csum & 0xFFFF) + (csum >> 16)
        return csum == 0xFFFF
    if ver == 6 and len(data) >= pos + 40:
        rest = len(data) - pos - 40 - struct.unpack("!H", data[pos + 4:pos + 6])[0]
        return 0 <= rest <= 8 and data[pos + 6] in (0, 6, 17, 43, 44, 51, 60)
    return False


def _endpoints(linktype: int, data: bytes):
    """(proto, ip sorgente, porta sorgente, ip destinazione, porta destinazione) o None.
    Se il tipo di collegamento non e' noto (o non torna), cerca un header IP valido nei primi byte."""
    try:
        pos = _ip_start(linktype, data)
    except (IndexError, struct.error):
        pos = None
    if pos is None or pos >= len(data) or not _looks_ip(data, pos):
        pos = next((i for i in range(0, min(len(data) - 20, 96)) if _looks_ip(data, i)), None)
        if pos is None:
            return None
    try:
        ver = data[pos] >> 4
        if ver == 4:
            ihl = (data[pos] & 0x0F) * 4
            if struct.unpack("!H", data[pos + 6:pos + 8])[0] & 0x1FFF:   # frammento successivo: senza porte
                return None
            proto = data[pos + 9]
            src = ipaddress.ip_address(data[pos + 12:pos + 16])
            dst = ipaddress.ip_address(data[pos + 16:pos + 20])
            pos += ihl
        elif ver == 6:
            proto = data[pos + 6]
            src = ipaddress.ip_address(data[pos + 8:pos + 24])
            dst = ipaddress.ip_address(data[pos + 24:pos + 40])
            pos += 40
            while proto in (0, 43, 60, 44, 51):
                if proto == 44:
                    if struct.unpack("!H", data[pos + 2:pos + 4])[0] & 0xFFF8:
                        return None
                    proto, pos = data[pos], pos + 8
                elif proto == 51:
                    proto, pos = data[pos], pos + (data[pos + 1] + 2) * 4
                else:
                    proto, pos = data[pos], pos + (data[pos + 1] + 1) * 8
        else:
            return None
        if proto not in (6, 17):
            return None
        sport, dport = struct.unpack("!HH", data[pos:pos + 4])
        return ("tcp" if proto == 6 else "udp"), _norm(src), sport, _norm(dst), dport
    except (IndexError, struct.error, ValueError):
        return None


def _norm(ip) -> str:
    if isinstance(ip, str):
        ip = ipaddress.ip_address(ip.split("%")[0])
    if ip.version == 6 and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return str(ip)


def _option(code: int, value: bytes) -> bytes:
    return struct.pack("<HH", code, len(value)) + value + b"\0" * _pad(len(value))


def _block(btype: int, body: bytes) -> bytes:
    length = 12 + len(body)
    return struct.pack("<II", btype, length) + body + struct.pack("<I", length)


def keep_only(parts: list[str], out_path: str, flows) -> dict:
    """Scrive in out_path (pcapng, little-endian) i soli pacchetti delle connessioni annotate dal relay,
    leggendo in ordine i file convertiti da pktmon. Ritorna {'read': letti, 'kept': tenuti, 'diagnostics': ...}."""
    wanted = set()
    for proto, addr, rport, lport in flows:
        try:
            wanted.add((proto, _norm(addr), int(rport), int(lport)))
        except ValueError:
            continue
    read = kept = 0
    diag: dict[str, int] = {}
    samples: list[str] = []
    tmp = out_path + ".tmp"
    with open(tmp, "wb") as out:
        appl = f"WebSnex {__version__} (pktmon, filtro sulle connessioni del relay)".encode("utf-8")
        out.write(_block(_SHB, struct.pack("<IHHq", 0x1A2B3C4D, 1, 0, -1) + _option(4, appl) + _option(0, b"")))
        outmap: dict[tuple, int] = {}     # (file, interfaccia, linktype effettivo) -> interfaccia in uscita
        for n_part, part in enumerate(parts):
            ifmap: dict[int, tuple[int, int, bytes]] = {}       # interfaccia del file -> (linktype, snaplen, opzioni)
            n_sec = 0
            for end, btype, body in _blocks(part):
                if btype == _SHB:
                    ifmap, n_sec = {}, n_sec + 1
                elif btype == _IDB:
                    linktype, _r, snaplen = struct.unpack(end + "HHI", body[:8])
                    opts = body[8:] if end == "<" else _tsresol_option(body[8:], end) + _option(0, b"")
                    ifmap[len(ifmap)] = (linktype, snaplen, opts)
                elif btype == _EPB:
                    ifid, ts_hi, ts_lo, caplen, origlen = struct.unpack(end + "IIIII", body[:20])
                    read += 1
                    if not ifmap:
                        diag["senza_interfaccia"] = diag.get("senza_interfaccia", 0) + 1
                        continue
                    if ifid not in ifmap:
                        ifid = max(ifmap)
                    linktype, snaplen, if_opts = ifmap[ifid]
                    data = body[20:20 + caplen]
                    eff = _effective_linktype(linktype, data)
                    key = f"linktype_{linktype}" + (f"_come_{eff}" if eff != linktype else "")
                    diag[key] = diag.get(key, 0) + 1
                    ep = _endpoints(eff, data)
                    if not ep:
                        diag["non_ip_tcp_udp"] = diag.get("non_ip_tcp_udp", 0) + 1
                        if len(samples) < 3:
                            samples.append(data[:48].hex())
                        continue
                    proto, src, sport, dst, dport = ep
                    if (proto, src, sport, dport) not in wanted and (proto, dst, dport, sport) not in wanted:
                        if PORT_FIRST <= sport <= PORT_LAST or PORT_FIRST <= dport <= PORT_LAST:
                            diag["porta_riservata_non_annotata"] = diag.get("porta_riservata_non_annotata", 0) + 1
                        continue
                    okey = (n_part, n_sec, ifid, eff)
                    if okey not in outmap:                     # l'interfaccia si scrive al primo pacchetto tenuto,
                        outmap[okey] = len(outmap)            # con il tipo di collegamento dei suoi frame
                        out.write(_block(_IDB, struct.pack("<HHI", eff, 0, snaplen) + if_opts))
                    opts = body[20 + caplen + _pad(caplen):] if end == "<" else b""
                    out.write(_block(_EPB, struct.pack("<IIIII", outmap[okey], ts_hi, ts_lo, caplen, origlen)
                                     + data + b"\0" * _pad(caplen) + opts))
                    kept += 1
                elif btype == _SPB:
                    read += 1                                    # senza interfaccia e orario: scartato
    os.replace(tmp, out_path)
    if read and not kept:                  # niente tenuto: quanto basta per capire il perche' (solo intestazioni)
        diag["intestazioni_esempio"] = samples
    return {"read": read, "kept": kept, "diagnostics": diag}


def inspect(path: str) -> dict:
    """Rilegge il file pcapng: numero di pacchetti, primo e ultimo (UTC), leggibilita'."""
    tsres: list[float] = []
    count, first, last = 0, None, None
    try:
        for end, btype, body in _blocks(path):
            if btype == _SHB:
                tsres = []
            elif btype == _IDB:
                tsres.append(_tsresol(body[8:], end))
            elif btype == _EPB:
                ifid, hi, lo = struct.unpack(end + "III", body[:12])
                t = ((hi << 32) | lo) * (tsres[ifid] if ifid < len(tsres) else 1e-6)
                first = t if first is None else min(first, t)
                last = t if last is None else max(last, t)
                count += 1
    except (OSError, ValueError, struct.error) as e:
        return {"readable": False, "check_error": str(e)}

    def fmt(t):
        return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f UTC") if t else ""
    return {"readable": True, "packets": count, "first_packet": fmt(first), "last_packet": fmt(last)}
