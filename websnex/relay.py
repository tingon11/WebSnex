# WebSnex — relay del browser forense.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Relay locale: fa uscire in rete il browser forense, e solo lui, da porte riservate.

Perche': la copia dei pacchetti deve contenere unicamente il traffico del browser forense. Windows
non sa catturare "per programma", quindi si rende riconoscibile il traffico: il browser e' configurato
per uscire soltanto attraverso questo relay (SOCKS5 su 127.0.0.1, nomi risolti dal relay), e il relay
apre ogni connessione verso Internet da una porta locale presa da un intervallo riservato
(PORT_FIRST-PORT_LAST) e annota porta locale, indirizzo e porta di destinazione di ognuna.
La cattura (pktmon, sulla sola scheda di uscita) alla chiusura viene ripulita: restano soltanto i
pacchetti delle connessioni annotate dal relay (i pacchetti degli altri programmi, anche quelli capitati
per caso su una porta dell'intervallo, vengono scartati e contati).

Il relay non apre ne' modifica nulla: inoltra i byte cosi' come sono. Il TLS resta tra browser e sito
(nessun certificato aggiunto, nessuna intercettazione). Anche le richieste DNS partono dal relay,
da una porta riservata, verso il DNS del PC: cosi' finiscono nella cattura.

Ogni connessione viene annotata (orari, nome chiesto dal browser, indirizzo, porte, byte) in
network/relay-log.jsonl: e' l'elenco di cio' che la cattura deve contenere.
"""
from __future__ import annotations

import json
import os
import random
import select
import socket
import struct
import subprocess
import threading
import time

from .custody import now
from .i18n import tr

PORT_FIRST, PORT_LAST = 21000, 24999        # fuori dall'intervallo dinamico di Windows (49152-65535)
_NO_WINDOW = 0x08000000


def network_facts() -> dict:
    """Scheda da cui il PC esce in Internet (anche una VPN): nome, descrizione e MAC (per trovarla fra i
    componenti di pktmon), IP locale, server DNS."""
    script = ("$f = Find-NetRoute -RemoteIPAddress 1.1.1.1; $ip = $f[0].IPAddress; $i = $f[1].InterfaceIndex; "
              "$a = Get-NetAdapter -InterfaceIndex $i; "
              "$d = (Get-DnsClientServerAddress -InterfaceIndex $i -AddressFamily IPv4).ServerAddresses -join ','; "
              "$a.InterfaceGuid + '|' + $a.Name + '|' + $ip + '|' + $d + '|' + $a.MacAddress + '|' + "
              "$a.InterfaceDescription")
    out = {"guid": "", "interface": "", "local_ip": "", "dns": [], "mac": "", "description": ""}
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                           capture_output=True, text=True, timeout=30, creationflags=_NO_WINDOW)
        guid, name, ip, dns, mac, desc = (r.stdout.strip().split("|", 5) + [""] * 6)[:6]
        if guid.startswith("{"):
            out.update(guid=guid, interface=name, local_ip=ip, dns=[d for d in dns.split(",") if d],
                       mac=mac.strip(), description=desc.strip())
    except (OSError, subprocess.SubprocessError):
        pass
    return out


class Relay:
    def __init__(self, log_path: str, dns_servers: list[str], upstream: tuple[str, str, int] | None = None) -> None:
        """upstream: ('HTTP'|'SOCKS5', host, porta) se in Config e' indicato un proxy (o Tor)."""
        self.dns_servers = dns_servers
        self.upstream = upstream
        self.connections = 0
        self.errors = 0
        self.dns_fallbacks = 0
        self.flows: list[tuple[str, str, int, int]] = []     # (tcp|udp, indirizzo remoto, porta remota, porta locale)
        self._next = random.randint(PORT_FIRST, PORT_LAST)
        self._lock = threading.Lock()
        self._cache: dict[str, tuple[float, list[str]]] = {}
        self._log = open(log_path, "a", encoding="utf-8")
        self._closing = False
        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server.bind(("127.0.0.1", 0))
        self.server.listen(128)
        self.port = self.server.getsockname()[1]
        threading.Thread(target=self._accept, daemon=True, name="relay").start()

    @property
    def capture_filter(self) -> str:
        return f"portrange {PORT_FIRST}-{PORT_LAST}"

    # ------------------------------------------------------------------ porte riservate
    def _bound(self, family: int, kind: int) -> socket.socket:
        """Un socket legato alla prossima porta libera dell'intervallo riservato."""
        for _ in range(PORT_LAST - PORT_FIRST + 1):
            with self._lock:
                port = self._next
                self._next = PORT_FIRST if port >= PORT_LAST else port + 1
            s = socket.socket(family, kind)
            try:
                s.bind(("::" if family == socket.AF_INET6 else "0.0.0.0", port))
                return s
            except OSError:
                s.close()
        raise OSError(tr("nessuna porta libera nell'intervallo riservato"))

    # ------------------------------------------------------------------ DNS (dal relay, da una porta riservata)
    def _query(self, name: str, qtype: int) -> list[str]:
        qid = random.randint(0, 0xFFFF)
        q = struct.pack("!HHHHHH", qid, 0x0100, 1, 0, 0, 0)
        q += b"".join(bytes([len(p)]) + p for p in name.encode("idna").split(b".") if p) + b"\0"
        q += struct.pack("!HH", qtype, 1)
        for server in self.dns_servers:
            s = self._bound(socket.AF_INET, socket.SOCK_DGRAM)
            port = s.getsockname()[1]
            try:
                s.settimeout(3)
                s.sendto(q, (server, 53))
                data, _ = s.recvfrom(4096)
            except OSError:
                self._write({"opened_utc": now()[0], "dns": name, "remote_ip": server, "remote_port": 53,
                             "local_port": port, "proto": "udp", "error": tr("nessuna risposta")})
                continue
            finally:
                s.close()
            if len(data) < 12 or struct.unpack("!H", data[:2])[0] != qid:
                continue
            self._write({"opened_utc": now()[0], "dns": name, "type": "A" if qtype == 1 else "AAAA",
                         "remote_ip": server, "remote_port": 53, "local_port": port, "proto": "udp"})
            if data[2] & 0x02:                              # risposta troncata: si passa al risolutore di sistema
                raise OSError(tr("risposta DNS troncata"))
            return self._answers(data, qtype)
        raise OSError(tr("nessun server DNS ha risposto"))

    @staticmethod
    def _skip_name(data: bytes, pos: int) -> int:
        while True:
            n = data[pos]
            if n == 0:
                return pos + 1
            if n & 0xC0 == 0xC0:
                return pos + 2
            pos += n + 1

    def _answers(self, data: bytes, qtype: int) -> list[str]:
        qd, an = struct.unpack("!HH", data[4:8])
        pos = 12
        for _ in range(qd):
            pos = self._skip_name(data, pos) + 4
        out = []
        for _ in range(an):
            pos = self._skip_name(data, pos)
            rtype, _cls, _ttl, rlen = struct.unpack("!HHIH", data[pos:pos + 10])
            pos += 10
            if rtype == qtype == 1 and rlen == 4:
                out.append(socket.inet_ntoa(data[pos:pos + 4]))
            elif rtype == qtype == 28 and rlen == 16:
                out.append(socket.inet_ntop(socket.AF_INET6, data[pos:pos + 16]))
            pos += rlen
        return out

    def resolve(self, name: str) -> tuple[list[str], bool]:
        """(indirizzi, True se ha risposto il risolutore di sistema invece del relay)."""
        try:
            socket.inet_pton(socket.AF_INET6 if ":" in name else socket.AF_INET, name)
            return [name], False                             # era gia' un indirizzo
        except OSError:
            pass
        hit = self._cache.get(name)
        if hit and time.monotonic() - hit[0] < 60:
            return hit[1], False
        fallback = False
        addrs: list[str] = []
        if self.dns_servers and name.lower() != "localhost":
            try:
                addrs = self._query(name, 1) or self._query(name, 28)
            except (OSError, struct.error, IndexError, UnicodeError):
                addrs = []
        if not addrs:
            fallback = True                                  # questa richiesta DNS non sara' nella cattura
            infos = socket.getaddrinfo(name, None, proto=socket.IPPROTO_TCP)
            addrs = list(dict.fromkeys(i[4][0] for i in sorted(infos, key=lambda i: i[0] != socket.AF_INET)))
        self._cache[name] = (time.monotonic(), addrs)
        return addrs, fallback

    # ------------------------------------------------------------------ connessioni
    def _accept(self) -> None:
        while not self._closing:
            try:
                client, _ = self.server.accept()
            except OSError:
                return
            threading.Thread(target=self._serve, args=(client,), daemon=True).start()

    @staticmethod
    def _read(sock: socket.socket, n: int) -> bytes:
        buf = b""
        while len(buf) < n:
            chunk = sock.recv(n - len(buf))
            if not chunk:
                raise OSError(tr("connessione chiusa"))
            buf += chunk
        return buf

    def _connect(self, host: str, port: int, rec: dict) -> socket.socket:
        if self.upstream:
            kind, uhost, uport = self.upstream
            rec["via"] = f"{kind} {uhost}:{uport}"
            target, tport = uhost, uport
        else:
            target, tport = host, port
        addrs, fallback = self.resolve(target)
        if fallback:
            rec["dns_fallback"] = True
            self.dns_fallbacks += 1
        last: Exception = OSError(tr("nessun indirizzo"))
        for addr in addrs[:4]:
            out = self._bound(socket.AF_INET6 if ":" in addr else socket.AF_INET, socket.SOCK_STREAM)
            try:
                out.settimeout(20)
                out.connect((addr, tport))
                rec.update(remote_ip=addr, remote_port=tport, local_ip=out.getsockname()[0],
                           local_port=out.getsockname()[1])
                break
            except OSError as e:
                last = e
                with self._lock:
                    self.flows.append(("tcp", addr, tport, out.getsockname()[1]))
                out.close()
        else:
            raise last
        if self.upstream:                                    # il nome lo risolve il proxy a monte
            if self.upstream[0] == "HTTP":
                out.sendall(f"CONNECT {host}:{port} HTTP/1.1\r\nHost: {host}:{port}\r\n\r\n".encode("idna"))
                head = b""
                while b"\r\n\r\n" not in head:
                    head += self._read(out, 1)
                if b" 200" not in head.split(b"\r\n", 1)[0]:
                    out.close()
                    raise OSError(tr("il proxy HTTP ha rifiutato: ") + head.split(b"\r\n", 1)[0].decode("latin-1"))
            else:
                out.sendall(b"\x05\x01\x00")
                if self._read(out, 2) != b"\x05\x00":
                    out.close()
                    raise OSError(tr("il proxy SOCKS5 chiede un'autenticazione"))
                name = host.encode("idna")
                out.sendall(b"\x05\x01\x00\x03" + bytes([len(name)]) + name + struct.pack("!H", port))
                rep = self._read(out, 4)
                if rep[1] != 0:
                    out.close()
                    raise OSError(tr("il proxy SOCKS5 ha rifiutato (codice {x})", x=rep[1]))
                self._read(out, {1: 4, 4: 16}.get(rep[3]) or self._read(out, 1)[0])
                self._read(out, 2)
        out.settimeout(None)
        return out

    def _serve(self, client: socket.socket) -> None:
        rec: dict = {"opened_utc": now()[0]}
        out = None
        up = down = 0
        try:
            client.settimeout(30)
            ver, n = self._read(client, 2)
            self._read(client, n)
            if ver != 5:
                return
            client.sendall(b"\x05\x00")
            ver, cmd, _rsv, atyp = self._read(client, 4)
            if atyp == 1:
                host = socket.inet_ntoa(self._read(client, 4))
            elif atyp == 3:
                host = self._read(client, self._read(client, 1)[0]).decode("idna")
            elif atyp == 4:
                host = socket.inet_ntop(socket.AF_INET6, self._read(client, 16))
            else:
                return
            port = struct.unpack("!H", self._read(client, 2))[0]
            rec.update(host=host, port=port)
            if cmd != 1:                                     # solo CONNECT: niente UDP fuori dal relay
                client.sendall(b"\x05\x07\x00\x01" + bytes(6))
                rec["error"] = tr("comando SOCKS {cmd} non ammesso", cmd=cmd)
                return
            try:
                out = self._connect(host, port, rec)
            except (OSError, UnicodeError) as e:
                rec["error"] = str(e)
                client.sendall(b"\x05\x04\x00\x01" + bytes(6))
                return
            client.sendall(b"\x05\x00\x00\x01" + bytes(6))
            client.settimeout(None)
            socks = [client, out]
            while socks and not self._closing:
                ready, _, _ = select.select(socks, [], [], 1.0)
                for s in ready:
                    try:
                        data = s.recv(65536)
                    except OSError:
                        data = b""
                    if not data:
                        socks = []
                        break
                    if s is client:
                        out.sendall(data)
                        up += len(data)
                    else:
                        client.sendall(data)
                        down += len(data)
        except (OSError, ValueError, IndexError):
            pass
        finally:
            for s in (client, out):
                try:
                    if s:
                        s.close()
                except OSError:
                    pass
            if "host" in rec:
                rec.update(closed_utc=now()[0], bytes_sent=up, bytes_received=down)
                with self._lock:
                    self.connections += 1
                    self.errors += 1 if rec.get("error") else 0
                self._write(rec)

    def _write(self, rec: dict) -> None:
        with self._lock:
            if rec.get("local_port") and rec.get("remote_ip"):
                self.flows.append((rec.get("proto", "tcp"), rec["remote_ip"], rec["remote_port"], rec["local_port"]))
            if not self._log.closed:
                self._log.write(json.dumps(rec, ensure_ascii=False) + "\n")
                self._log.flush()

    def close(self) -> None:
        self._closing = True
        try:
            self.server.close()
        except OSError:
            pass
        time.sleep(1.3)                                      # le connessioni aperte si chiudono e si annotano
        with self._lock:
            if not self._log.closed:
                self._log.flush()
                os.fsync(self._log.fileno())
                self._log.close()
