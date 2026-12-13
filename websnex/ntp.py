# WebSnex — controllo dell'ora.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Scarto dell'orologio del PC rispetto a un server NTP (SNTP, RFC 4330), solo libreria standard."""
from __future__ import annotations

import socket
import struct
import time
from .i18n import tr

NTP_EPOCH = 2208988800  # secondi fra 1900-01-01 e 1970-01-01


def _ts(data: bytes, offset: int) -> float:
    sec, frac = struct.unpack("!II", data[offset:offset + 8])
    return sec - NTP_EPOCH + frac / 2 ** 32


def query(server: str, timeout: float = 4.0) -> dict:
    """{'server', 'offset' (s, positivo = PC indietro), 'delay' (s), 'server_time' (epoch)}."""
    packet = b"\x23" + 47 * b"\0"          # LI=0, VN=4, Mode=3 (client)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(timeout)
        t1 = time.time()
        s.sendto(packet, (server, 123))
        data, _ = s.recvfrom(512)
        t4 = time.time()
    if len(data) < 48:
        raise OSError(tr("risposta NTP troppo corta"))
    t2, t3 = _ts(data, 32), _ts(data, 40)
    return {"server": server, "offset": ((t2 - t1) + (t3 - t4)) / 2,
            "delay": (t4 - t1) - (t3 - t2), "server_time": t3}
