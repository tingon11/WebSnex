# WebSnex — server DNS.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Quale server DNS usa l'acquisizione: quello del PC (di solito il router) o uno pubblico scelto in Config.

Vale per il relay della copia dei pacchetti (richieste DNS in chiaro, verso il server scelto, dentro la
cattura), per il rilievo DNS del sito (dns_<sito>.txt) e, senza copia dei pacchetti, per il browser forense,
che usa il DNS-over-HTTPS dello stesso fornitore (con un IP personalizzato il browser resta sul DNS del PC).
Con un proxy che risolve i nomi (SOCKS5 con DNS remoto, Tor) i nomi li risolve il proxy.
"""
from __future__ import annotations

import ipaddress
import random
import socket
import struct

from .i18n import tr

DNS_MODES = ("sistema", "Google", "Cloudflare", "Quad9", "personalizzato")
PROVIDERS = {
    "Google": (["8.8.8.8", "8.8.4.4"], "https://dns.google/dns-query"),
    "Cloudflare": (["1.1.1.1", "1.0.0.1"], "https://cloudflare-dns.com/dns-query"),
    "Quad9": (["9.9.9.9", "149.112.112.112"], "https://dns.quad9.net/dns-query"),
}


def custom_servers(text: str) -> list[str]:
    """Indirizzi IP validi (IPv4/IPv6) da una riga 'a, b'."""
    out = []
    for part in str(text or "").replace(";", ",").replace(" ", ",").split(","):
        try:
            out.append(str(ipaddress.ip_address(part.strip())))
        except ValueError:
            continue
    return out


def choice(s, system_dns: list[str] | None = None) -> dict:
    """{'mode', 'label', 'servers', 'doh'}: il resolver scelto in Config. servers vuoto = quello del PC."""
    mode = s.dns_mode if s.dns_mode in DNS_MODES else "sistema"
    if mode in PROVIDERS:
        servers, doh = PROVIDERS[mode]
        return {"mode": mode, "label": f"{mode} ({', '.join(servers)})", "servers": list(servers), "doh": doh}
    if mode == "personalizzato" and custom_servers(s.dns_custom):
        servers = custom_servers(s.dns_custom)
        return {"mode": mode, "label": tr("personalizzato ({servers})", servers=", ".join(servers)),
                "servers": servers, "doh": ""}
    sys_dns = [d for d in (system_dns or []) if d]
    label = tr("del PC ({servers})", servers=", ".join(sys_dns)) if sys_dns else tr("del PC")
    return {"mode": "sistema", "label": label, "servers": [], "doh": ""}


def _skip_name(data: bytes, pos: int) -> int:
    while True:
        n = data[pos]
        if n == 0:
            return pos + 1
        if n & 0xC0 == 0xC0:
            return pos + 2
        pos += n + 1


def query(name: str, server: str, qtype: int = 1, timeout: float = 4.0) -> list[str]:
    """Una richiesta DNS (A=1, AAAA=28) a un server preciso. OSError se non risponde."""
    qid = random.randint(0, 0xFFFF)
    q = struct.pack("!HHHHHH", qid, 0x0100, 1, 0, 0, 0)
    q += b"".join(bytes([len(p)]) + p for p in name.encode("idna").split(b".") if p) + b"\0"
    q += struct.pack("!HH", qtype, 1)
    family = socket.AF_INET6 if ":" in server else socket.AF_INET
    with socket.socket(family, socket.SOCK_DGRAM) as s:
        s.settimeout(timeout)
        s.sendto(q, (server, 53))
        data, _ = s.recvfrom(4096)
    if len(data) < 12 or struct.unpack("!H", data[:2])[0] != qid:
        raise OSError(tr("risposta DNS non valida"))
    qd, an = struct.unpack("!HH", data[4:8])
    pos = 12
    for _ in range(qd):
        pos = _skip_name(data, pos) + 4
    out = []
    for _ in range(an):
        pos = _skip_name(data, pos)
        rtype, _cls, _ttl, rlen = struct.unpack("!HHIH", data[pos:pos + 10])
        pos += 10
        if rtype == qtype == 1 and rlen == 4:
            out.append(socket.inet_ntoa(data[pos:pos + 4]))
        elif rtype == qtype == 28 and rlen == 16:
            out.append(socket.inet_ntop(socket.AF_INET6, data[pos:pos + 16]))
        pos += rlen
    return out
