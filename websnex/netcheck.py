# WebSnex — rilievi di rete.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Rilievi sul sito prima dell'acquisizione: risoluzione DNS, whois del dominio, traceroute.

Solo libreria standard e il traceroute del sistema. Ogni funzione restituisce testo
da salvare nel fascicolo; gli errori diventano testo, non eccezioni.
"""
from __future__ import annotations

import socket
import subprocess
import sys
from urllib.parse import urlsplit


def host_of(url: str) -> str:
    if "://" not in url:
        url = "https://" + url
    return urlsplit(url).hostname or ""


def dns(host: str) -> tuple[list[str], str]:
    """(indirizzi, testo)."""
    try:
        infos = socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
    except OSError as e:
        return [], f"{host}: risoluzione non riuscita: {e}\n"
    addrs = list(dict.fromkeys(i[4][0] for i in infos))
    lines = [f"{host}"] + [f"  {a}" for a in addrs]
    for a in addrs[:4]:
        try:
            lines.append(f"  PTR {a} -> {socket.gethostbyaddr(a)[0]}")
        except OSError:
            pass
    return addrs, "\n".join(lines) + "\n"


def _whois_query(server: str, query: str, timeout: float = 8.0) -> str:
    with socket.create_connection((server, 43), timeout=timeout) as s:
        s.sendall(query.encode("idna") + b"\r\n")
        data = b""
        while chunk := s.recv(4096):
            data += chunk
            if len(data) > 200_000:
                break
    return data.decode("utf-8", "replace").replace("\r\n", "\n")


def whois(host: str) -> str:
    """Whois del dominio registrato: IANA indica il server del TLD, che viene poi interrogato."""
    parts = host.rstrip(".").split(".")
    if len(parts) < 2:
        return f"{host}: non è un nome di dominio\n"
    out = []
    try:
        iana = _whois_query("whois.iana.org", parts[-1])
        server = next((l.split(":", 1)[1].strip() for l in iana.splitlines() if l.lower().startswith("whois:")), "")
        if not server:
            return f"{host}: nessun server whois per .{parts[-1]}\n"
        # dal nome piu' corto (dominio.tld) al piu' lungo, finche' il registro risponde con un record
        for n in (2, 3):
            if len(parts) < n:
                break
            domain = ".".join(parts[-n:])
            text = _whois_query(server, domain)
            out.append(f"# whois {domain} @ {server}\n{text.strip()}\n")
            low = text.lower()
            if not any(k in low for k in ("no match", "not found", "no entries", "no data found")):
                break
    except OSError as e:
        out.append(f"{host}: whois non riuscito: {e}\n")
    return "\n".join(out)


def traceroute(target: str, max_hops: int = 20, timeout: float = 90.0) -> str:
    if sys.platform == "win32":
        cmd = ["tracert", "-d", "-h", str(max_hops), "-w", "1000", target]
        flags = {"creationflags": 0x08000000}          # CREATE_NO_WINDOW
    else:
        cmd, flags = ["traceroute", "-n", "-m", str(max_hops), "-w", "1", target], {}
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=timeout, **flags)
        enc = "oem" if sys.platform == "win32" else "utf-8"
        return "$ " + " ".join(cmd) + "\n" + r.stdout.decode(enc, "replace").replace("\r\n", "\n")
    except subprocess.TimeoutExpired as e:
        partial = (e.stdout or b"").decode("oem" if sys.platform == "win32" else "utf-8", "replace")
        return "$ " + " ".join(cmd) + "\n" + partial.replace("\r\n", "\n") + f"\n[interrotto dopo {timeout:.0f} s]\n"
    except OSError as e:
        return f"traceroute non disponibile: {e}\n"
