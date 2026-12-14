# WebSnex — gestione dei casi.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Elenco dei casi, creazione, contenuto delle sessioni e sigillo del caso.

Un caso e' una cartella dentro la cartella dei casi (vedi acquisition.py). Lo stato:

    aperto       si possono aggiungere sessioni
    sigillato    c'e' seal.json: niente piu' sessioni, report o scritture nel registro di audit

Sigillo del caso (seal_case):
    1. verifica della catena del registro di audit e dei manifest di ogni sessione (impronte ricalcolate,
       marca temporale RFC 3161 e firma CMS del manifest se presenti)
    2. report finali in reports/: uno del caso con tutte le sessioni e uno per sessione (PDF e HTML)
    3. seal.json: l'impronta SHA-256 di ogni file del caso (report compresi), l'ultima impronta del registro
       di audit e l'esito delle verifiche; seal.json.sha256 accanto e, se la marca temporale e' attiva,
       seal.json.tsr (marca RFC 3161 su seal.json: data certa del sigillo, verificabile anche senza rete)
    4. ultima riga del registro di audit: "caso_sigillato", con l'impronta di seal.json
    5. tutti i file del caso diventano di sola lettura

verify_seal() rifa' tutti i conti e dice se, dopo il sigillo, qualcosa e' stato aggiunto, tolto o cambiato.
Questo modulo legge i file solo in lettura: le uniche scritture sono quelle del sigillo e di create_case.
"""
from __future__ import annotations

import json
import os
import shutil
import stat
import zipfile
from datetime import datetime
from dataclasses import dataclass, field
from typing import Callable

from . import __version__, custody, pki
from .settings import CASE_FIELDS, Settings
from .i18n import tr

SEAL_FILE = "seal.json"
SEAL_SIDE_FILES = (SEAL_FILE + ".sha256", SEAL_FILE + ".tsr")   # accanto a seal.json, non elencati al suo interno
AUDIT_FILE = "audit.jsonl"
CASE_FILE = "case.json"
REPORTS_DIR = "reports"
ARCHIVE_DIR = "_archivio"              # dentro la cartella dei casi: un caso archiviato per sottocartella
ARCHIVE_INFO = "archivio.json"
REGISTRY_FILE = "_registro-casi.jsonl"  # registro (a catena di hash) di eliminazioni, archiviazioni, esportazioni
# eventi che lasciano un file di prova nella cartella della sessione
EVIDENCE_EVENTS = ("screenshot", "html", "download", "rilievo_rete", "registro_rete", "cattura_pacchetti",
                   "registro_connessioni", "chiavi_tls", "video_originale", "video_registrato",
                   "registro_contenuti", "har", "filmato_sessione", "filmato_fotogrammi", "registro_azioni")


class SealedError(RuntimeError):
    """Operazione di scrittura chiesta su un caso sigillato."""


def is_sealed(case_root: str) -> bool:
    return os.path.isfile(os.path.join(case_root, SEAL_FILE))


def ensure_open(case_root: str) -> None:
    if is_sealed(case_root):
        raise SealedError(tr("Il caso in {case_root} è sigillato: non si possono aggiungere sessioni né scrivere nel "
                             "suo registro. Apri un nuovo caso dalla scheda Casi.", case_root=case_root))


def read_audit(case_root: str) -> list[dict]:
    path = os.path.join(case_root, AUDIT_FILE)
    rows = []
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    try:
                        rows.append(json.loads(line))
                    except ValueError:
                        rows.append({"event": "riga_illeggibile", "descr": line[:200]})
    except OSError:
        pass
    return rows


def _read_json(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


# ====================================================================== elenco
@dataclass
class SessionInfo:
    sid: str
    opened: dict = field(default_factory=dict)       # evento sessione_aperta
    closed: dict = field(default_factory=dict)       # evento sessione_chiusa
    seal: dict = field(default_factory=dict)         # evento sigillo (manifest della sessione)
    rows: list = field(default_factory=list)         # tutti gli eventi della sessione
    deleted: dict = field(default_factory=dict)      # evento sessione_eliminata (la cartella non c'e' piu')

    @property
    def evidence(self) -> list[dict]:
        return [r for r in self.rows if r.get("event") in EVIDENCE_EVENTS and (r.get("file") or r.get("external_path"))]

    @property
    def notes(self) -> list[dict]:
        return [r for r in self.rows if r.get("event") == "nota"]


@dataclass
class CaseInfo:
    root: str
    folder: str
    case: dict
    sealed: bool
    seal: dict
    sessions: list[SessionInfo]
    first_utc: str = ""
    last_local: str = ""
    created_local: str = ""

    @property
    def number(self) -> str:
        return str(self.case.get("case_number") or self.folder)

    @property
    def status(self) -> str:
        return "sigillato" if self.sealed else "aperto"

    @property
    def open_sessions(self) -> list[str]:
        return [s.sid for s in self.sessions if not s.closed and not s.deleted]

    @property
    def active_sessions(self) -> list[SessionInfo]:
        return [s for s in self.sessions if not s.deleted]


def sessions_of(audit: list[dict]) -> list[SessionInfo]:
    out: dict[str, SessionInfo] = {}
    for r in audit:
        if r.get("event") == "sessione_eliminata" and r.get("deleted_session"):
            s = out.setdefault(str(r["deleted_session"]), SessionInfo(str(r["deleted_session"])))
            s.deleted = r
            s.rows.append(r)
            continue
        sid = str(r.get("session") or "")
        if not sid:
            continue
        s = out.setdefault(sid, SessionInfo(sid))
        s.rows.append(r)
        ev = r.get("event")
        if ev == "sessione_aperta" and not s.opened:
            s.opened = r
        elif ev == "sessione_chiusa" and not s.closed:
            s.closed = r
        elif ev == "sigillo" and not s.seal:
            s.seal = r
    return list(out.values())


def load_case(case_root: str) -> CaseInfo:
    audit = read_audit(case_root)
    meta = _read_json(os.path.join(case_root, CASE_FILE))
    case = meta.get("case") or next((r.get("case") for r in reversed(audit) if r.get("case")), {}) or {}
    seal = _read_json(os.path.join(case_root, SEAL_FILE)) if is_sealed(case_root) else {}
    return CaseInfo(root=case_root, folder=os.path.basename(case_root), case=case, sealed=bool(seal) or
                    is_sealed(case_root), seal=seal, sessions=sessions_of(audit),
                    first_utc=str(audit[0].get("utc", "")) if audit else str(meta.get("created_utc", "")),
                    last_local=str(audit[-1].get("local", "")) if audit else str(meta.get("updated_local", "")),
                    created_local=str(meta.get("created_local") or (audit[0].get("local", "") if audit else "")))


def list_cases(base: str) -> list[CaseInfo]:
    """I casi nella cartella dei casi, dal piu' recente."""
    out = []
    try:
        names = os.listdir(base)
    except OSError:
        return out
    for n in names:
        root = os.path.join(base, n)
        if os.path.isdir(root) and (os.path.isfile(os.path.join(root, CASE_FILE))
                                    or os.path.isfile(os.path.join(root, AUDIT_FILE))):
            out.append(load_case(root))
    out.sort(key=lambda c: c.last_local, reverse=True)
    return out


def create_case(base: str, settings: Settings, safe_name: Callable[[str], str]) -> str:
    """Nuovo caso: la cartella, case.json e la prima riga del registro di audit. Restituisce la cartella."""
    if not settings.case_number.strip():
        raise ValueError(tr("Indica il numero del caso."))
    root = os.path.join(base, safe_name(settings.case_number))
    if os.path.exists(root):
        raise FileExistsError(tr("Esiste già un caso con questo numero: {root}", root=root))
    os.makedirs(root)
    case = {k: getattr(settings, k) for k in CASE_FIELDS}
    utc, local = custody.now()
    with open(os.path.join(root, CASE_FILE), "w", encoding="utf-8") as f:
        json.dump({"created_utc": utc, "created_local": local, "updated_utc": utc, "updated_local": local,
                   "case": case, "last_session": ""}, f, indent=1, ensure_ascii=False)
    log = custody.Custody(os.path.join(root, AUDIT_FILE), chained=settings.hash_chain)
    try:
        log.common = {"session": "", "operator": settings.operator_name}
        log.add("caso_aperto", descr=tr("caso {case_number} aperto (nuovo registro di audit)", case_number=settings.case_number), case=case,
                websnex_version=__version__)
    finally:
        log.close()
    return root


# ====================================================================== verifiche
def check_session_manifest(case_root: str, sid: str) -> dict:
    """Ricalcola le impronte dei file elencati nel manifest della sessione."""
    folder = os.path.join(case_root, sid)
    mpath = os.path.join(folder, "manifest.json")
    res = {"session": sid, "manifest": os.path.isfile(mpath), "files": 0, "ok": 0, "changed": [], "missing": [],
           "manifest_sha256_ok": None, "timestamp": None, "signature": None}
    if not res["manifest"]:
        return res
    # marca temporale e firma, se presenti: ok None = non verificabili qui (librerie mancanti)
    if os.path.isfile(mpath + pki.TSR_SUFFIX):
        r = pki.verify_timestamp(mpath)
        res["timestamp"] = {k: r.get(k) for k in ("ok", "error", "gen_time_utc", "gen_time_local", "serial",
                                                   "tsr_sha256") if r.get(k) not in (None, "")}
        res["timestamp"]["ok"] = r.get("ok")
        res["timestamp"]["tsa"] = (r.get("tsa_certificate") or {}).get("subject_cn") or r.get("tsa_name", "")
        res["timestamp"]["text"] = pki.describe_check(tr("marca temporale"), r)
    if os.path.isfile(mpath + pki.P7S_SUFFIX):
        r = pki.verify_signature(mpath)
        sig = r.get("signer") or {}
        res["signature"] = {"ok": r.get("ok"), "error": r.get("error", ""), "signer": sig.get("subject_cn", ""),
                            "issuer": sig.get("issuer_cn", ""), "serial": sig.get("serial", ""),
                            "signing_time_utc": r.get("signing_time_utc", ""), "p7s_sha256": r.get("p7s_sha256", ""),
                            "text": pki.describe_check(tr("firma"), r)}
    data = _read_json(mpath)
    side = os.path.join(folder, "manifest.json.sha256")
    try:
        with open(side, encoding="utf-8") as f:
            want = f.read().split()[0]
        res["manifest_sha256_ok"] = custody.file_hashes(mpath)["sha256"] == want
    except (OSError, IndexError):
        res["manifest_sha256_ok"] = None
    for item in data.get("files", []):
        res["files"] += 1
        p = os.path.join(folder, str(item.get("file", "")).replace("/", os.sep))
        if not os.path.isfile(p):
            res["missing"].append(item.get("file"))
        elif custody.file_hashes(p)["sha256"] != item.get("sha256"):
            res["changed"].append(item.get("file"))
        else:
            res["ok"] += 1
    return res


def missing_timestamps(case_root: str) -> list[str]:
    """Sessioni chiuse con manifest ma senza una marca temporale valida (da chiedere in ritardo)."""
    out = []
    for s in load_case(case_root).active_sessions:
        mpath = os.path.join(case_root, s.sid, "manifest.json")
        if not (s.closed and s.seal and os.path.isfile(mpath)):
            continue
        if not os.path.isfile(mpath + pki.TSR_SUFFIX) or pki.verify_timestamp(mpath).get("ok") is False:
            out.append(s.sid)
    return out


def timestamp_session(case_root: str, sid: str, settings: Settings,
                      progress: Callable[[str], None] = lambda _t: None) -> dict:
    """Marca temporale posticipata del manifest di una sessione gia' chiusa, in un caso aperto.

    Non tocca il manifest ne' le righe gia' scritte: prima controlla che manifest.json coincida ancora con il suo
    .sha256 e con l'impronta annotata nel registro alla chiusura della sessione, poi salva manifest.json.tsr e
    aggiunge in coda al registro una riga "marca_temporale" con late=True (l'ora della marca e' quella reale della
    TSA, quindi successiva alla chiusura). Una marca precedente non valida viene conservata, rinominata."""
    ensure_open(case_root)
    ok, why = pki.available()
    if not ok:
        raise pki.PkiError(why)
    info = load_case(case_root)
    s = next((x for x in info.active_sessions if x.sid == sid), None)
    if s is None:
        raise RuntimeError(tr("sessione {sid} non trovata nel caso", sid=sid))
    if not s.closed or not s.seal:
        raise RuntimeError(tr("la sessione {sid} non è chiusa o non ha il manifest", sid=sid))
    mpath = os.path.join(case_root, sid, "manifest.json")
    digest = custody.file_hashes(mpath)["sha256"]
    if digest != s.seal.get("manifest_sha256"):
        raise RuntimeError(tr("manifest.json non coincide con l'impronta annotata nel registro alla chiusura: "
                           "marca temporale rifiutata"))
    try:
        with open(mpath + ".sha256", encoding="utf-8") as f:
            if f.read().split()[0] != digest:
                raise RuntimeError(tr("manifest.json non coincide con manifest.json.sha256: marca temporale rifiutata"))
    except (OSError, IndexError):
        pass
    tsr = mpath + pki.TSR_SUFFIX
    old = ""
    if os.path.isfile(tsr):
        if pki.verify_timestamp(mpath).get("ok"):
            raise RuntimeError(tr("la sessione {sid} ha già una marca temporale valida", sid=sid))
        old = f"{tsr}.non-valida-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        os.replace(tsr, old)
    urls = pki.tsa_list(settings.tsa_url, settings.tsa_fallback)
    rel = f"{sid}/manifest.json{pki.TSR_SUFFIX}"
    operator = settings.operator_name or str(info.case.get("operator_name", ""))
    progress(tr("chiedo la marca temporale del manifest della sessione {sid}…", sid=sid))
    log = custody.Custody(os.path.join(case_root, AUDIT_FILE), chained=settings.hash_chain)
    try:
        log.common = {"session": sid, "operator": operator}
        try:
            r, attempts = pki.timestamp_any(mpath, urls, log=progress)
        except pki.PkiError as e:
            log.add("marca_temporale", descr=tr("marca temporale posticipata non ottenuta: {e}", e=e), late=True,
                    tsa_url=" ".join(urls), error=str(e), attempts=getattr(e, "attempts", []))
            raise
        descr, fields = pki.timestamp_audit(r, rel, attempts, late=True)
        if old:
            fields["replaced"] = os.path.relpath(old, case_root).replace(os.sep, "/")
        return log.add("marca_temporale", descr=descr, manifest_sha256=digest, **fields)
    finally:
        log.close()


def verify_case(case_root: str, progress: Callable[[str], None] = lambda _t: None) -> dict:
    """Catena del registro di audit + manifest di ogni sessione."""
    audit_path = os.path.join(case_root, AUDIT_FILE)
    progress(tr("verifico la catena del registro di audit…"))
    try:
        chain_ok, chain_text = custody.verify(audit_path)
    except (OSError, ValueError) as e:
        chain_ok, chain_text = False, tr("non leggibile: {e}", e=e)
    info = load_case(case_root)
    manifests = []
    for s in info.sessions:
        if s.deleted:                      # eliminata dall'operatore: annotata nel registro, niente da ricalcolare
            manifests.append({"session": s.sid, "deleted": True, "deleted_utc": s.deleted.get("utc", ""),
                              "reason": s.deleted.get("reason", ""), "manifest": False, "files": 0, "ok": 0,
                              "changed": [], "missing": [], "manifest_sha256_ok": None})
            continue
        progress(tr("ricalcolo le impronte della sessione {sid}…", sid=s.sid))
        manifests.append(check_session_manifest(case_root, s.sid))
    problems = sum(len(m["changed"]) + len(m["missing"]) for m in manifests) + \
        sum(1 for m in manifests if m["manifest_sha256_ok"] is False) + \
        sum(1 for m in manifests for k in ("timestamp", "signature") if m.get(k) and m[k].get("ok") is False)
    return {"chain_ok": chain_ok, "chain": chain_text, "sessions": len(info.active_sessions),
            "deleted_sessions": [s.sid for s in info.sessions if s.deleted],
            "open_sessions": info.open_sessions, "manifests": manifests, "problems": problems,
            "ok": chain_ok and problems == 0 and not info.open_sessions}


def _case_files(case_root: str) -> list[str]:
    """Tutti i file del caso, percorsi relativi con '/', tranne sigillo e registro di audit."""
    out = []
    for root, dirs, names in os.walk(case_root):
        dirs.sort()
        for n in sorted(names):
            rel = os.path.relpath(os.path.join(root, n), case_root).replace(os.sep, "/")
            if rel in (SEAL_FILE, AUDIT_FILE) + SEAL_SIDE_FILES:
                continue
            out.append(rel)
    return out


def _make_read_only(case_root: str) -> int:
    n = 0
    for root, _dirs, names in os.walk(case_root):
        for name in names:
            p = os.path.join(root, name)
            try:
                os.chmod(p, stat.S_IREAD | stat.S_IRGRP | stat.S_IROTH)
                n += 1
            except OSError:
                pass
    return n


# ====================================================================== sigillo
def seal_case(case_root: str, settings: Settings, progress: Callable[[str], None] = lambda _t: None) -> dict:
    """Sigilla il caso. Restituisce il contenuto di seal.json. Non va chiamata con una sessione del caso aperta."""
    from . import report

    ensure_open(case_root)
    audit_path = os.path.join(case_root, AUDIT_FILE)
    if not os.path.isfile(audit_path):
        raise RuntimeError(tr("Il caso non ha un registro di audit: niente da sigillare."))
    info = load_case(case_root)
    operator = settings.operator_name or str(info.case.get("operator_name", ""))

    # 0. marche temporali mancanti (TSA non raggiungibile alla chiusura della sessione): un ultimo tentativo
    if settings.tsa_enabled and pki.available()[0]:
        for sid in missing_timestamps(case_root):
            try:
                timestamp_session(case_root, sid, settings, progress)
            except Exception as e:  # noqa: BLE001 - il sigillo prosegue, il registro dice perche'
                progress(tr("marca temporale della sessione {sid} non ottenuta: {e}", sid=sid, e=e))
        info = load_case(case_root)

    # 1. verifiche, annotate nel registro
    check = verify_case(case_root, progress)
    log = custody.Custody(audit_path, chained=settings.hash_chain)
    try:
        log.common = {"session": "", "operator": operator}
        text = (tr("verifica prima del sigillo: registro {x} ({chain}), {sessions} sessioni, ", x='integro' if check['chain_ok'] else 'ALTERATO', chain=check['chain'], sessions=check['sessions'])
                + (tr("impronte dei manifest coincidenti") if check["problems"] == 0
                   else tr("{problems} problemi (file con impronta diversa o mancanti, marca o firma non valide)", problems=check['problems'])))
        if check["open_sessions"]:
            text += tr(", sessioni non chiuse: {x}", x=', '.join(check['open_sessions']))
        log.add("verifica_caso", descr=text, chain_ok=check["chain_ok"], chain=check["chain"],
                problems=check["problems"], open_sessions=check["open_sessions"],
                manifests=[{k: m.get(k) for k in ("session", "manifest", "files", "ok", "changed", "missing",
                                                   "manifest_sha256_ok", "timestamp", "signature")}
                           for m in check["manifests"]])
    finally:
        log.close()

    # 2. report finali (ciascuno annotato nel registro con la sua impronta)
    try:
        reports = report.build_final(case_root, settings, check, progress)
    except Exception as e:
        log = custody.Custody(audit_path, chained=settings.hash_chain)
        try:
            log.common = {"session": "", "operator": operator}
            log.add("sigillo_non_riuscito", descr=tr("sigillo del caso non riuscito: {e}", e=e), error=str(e))
        finally:
            log.close()
        raise

    # 3. seal.json con l'impronta di ogni file del caso
    progress(tr("calcolo le impronte di tutti i file del caso…"))
    files = []
    for rel in _case_files(case_root):
        p = os.path.join(case_root, rel.replace("/", os.sep))
        files.append({"file": rel, "size": os.path.getsize(p), **custody.file_hashes(p)})
    audit = read_audit(case_root)
    utc, local = custody.now()
    seal = {
        "type": "websnex-case-seal", "websnex_version": __version__,
        "case_number": info.case.get("case_number") or info.folder, "case": info.case,
        "sealed_utc": utc, "sealed_local": local, "operator": operator,
        "audit_file": AUDIT_FILE, "audit_lines_before_seal": len(audit),
        "audit_head": audit[-1].get("hash", "") if audit else "",
        "audit_sha256_before_seal": custody.file_hashes(audit_path)["sha256"],
        "sessions": [{"session": s.sid, "opened_utc": s.opened.get("utc", ""), "closed_utc": s.closed.get("utc", ""),
                      "manifest_sha256": s.seal.get("manifest_sha256", ""),
                      **({"deleted_utc": s.deleted.get("utc", ""), "deleted_by": s.deleted.get("operator", ""),
                          "deleted_reason": s.deleted.get("reason", "")} if s.deleted else {}),
                      **_trust_of(check, s.sid)} for s in info.sessions],
        "verification": {k: check[k] for k in ("chain_ok", "chain", "problems", "open_sessions")},
        "reports": [r for r in reports],
        "files": files,
        "note": "Dopo il sigillo il registro di audit contiene una sola riga in piu' ('caso_sigillato', con "
                "l'impronta di questo file). Ogni file del caso e' elencato qui con la sua impronta.",
    }
    seal_path = os.path.join(case_root, SEAL_FILE)
    with open(seal_path, "w", encoding="utf-8") as f:
        json.dump(seal, f, indent=1, ensure_ascii=False)
    digest = custody.file_hashes(seal_path)["sha256"]
    with open(seal_path + ".sha256", "w", encoding="utf-8") as f:
        f.write(f"{digest}  {SEAL_FILE}\n")

    # 3b. marca temporale RFC 3161 su seal.json: copre report, registro fino al sigillo e impronta di ogni file
    seal_ts: dict = {}
    if settings.tsa_enabled and pki.available()[0]:
        progress(tr("chiedo la marca temporale di seal.json…"))
        try:
            r, attempts = pki.timestamp_any(seal_path, pki.tsa_list(settings.tsa_url, settings.tsa_fallback),
                                            log=progress)
            seal_ts = {"file": SEAL_FILE + pki.TSR_SUFFIX, "tsa_url": r.get("tsa_url", ""),
                       "tsr_sha256": r["tsr_sha256"], "gen_time_utc": r["gen_time_utc"],
                       "gen_time_local": r["gen_time_local"], "serial": r["serial"],
                       "tsa": (r.get("tsa_certificate") or {}).get("subject_cn") or r.get("tsa_name", ""),
                       "attempts": attempts if len(attempts) > 1 else []}
        except pki.PkiError as e:
            seal_ts = {"error": str(e), "attempts": getattr(e, "attempts", [])}
            progress(tr("marca temporale di seal.json non ottenuta: {e}", e=e))

    # 4. ultima riga del registro (seal.json esiste gia': nessuno potra' piu' riaprire il registro)
    log = custody.Custody(audit_path, chained=settings.hash_chain, allow_sealed=True)
    try:
        log.common = {"session": "", "operator": operator}
        descr = tr("caso sigillato: {n_files} file, seal.json sha256 {x}…", n_files=len(files), x=digest[:16])
        if seal_ts.get("gen_time_utc"):
            descr += tr(" · marca temporale di seal.json: {gen_time_utc} (TSA {tsa})", gen_time_utc=seal_ts["gen_time_utc"],
                        tsa=seal_ts["tsa"])
        elif seal_ts.get("error"):
            descr += tr(" · marca temporale di seal.json non ottenuta: {e}", e=seal_ts["error"])
        last = log.add("caso_sigillato", descr=descr, seal_file=SEAL_FILE, seal_sha256=digest, files=len(files),
                       audit_head=seal["audit_head"], **({"seal_timestamp": seal_ts} if seal_ts else {}))
    finally:
        log.close()

    # 5. sola lettura
    progress(tr("rendo i file di sola lettura…"))
    _make_read_only(case_root)
    seal["seal_sha256"] = digest
    seal["final_audit_hash"] = last.get("hash", "")
    seal["seal_timestamp"] = seal_ts
    progress(tr("caso sigillato"))
    return seal


def _trust_of(check: dict, sid: str) -> dict:
    """Marca temporale e firma del manifest di una sessione, come le ha trovate la verifica."""
    m = next((m for m in check.get("manifests", []) if m.get("session") == sid), {})
    out = {}
    if m.get("timestamp"):
        t = m["timestamp"]
        out["manifest_timestamp"] = {k: t.get(k) for k in ("ok", "gen_time_utc", "tsa", "serial", "tsr_sha256")}
    if m.get("signature"):
        g = m["signature"]
        out["manifest_signature"] = {k: g.get(k) for k in ("ok", "signer", "issuer", "serial", "p7s_sha256")}
    return out


def verify_seal(case_root: str, progress: Callable[[str], None] = lambda _t: None) -> tuple[bool, list[str]]:
    """Rifa' i conti del sigillo: (tutto integro, righe di esito)."""
    out: list[str] = []
    ok = True
    seal_path = os.path.join(case_root, SEAL_FILE)
    if not os.path.isfile(seal_path):
        return False, [tr("il caso non è sigillato")]
    digest = custody.file_hashes(seal_path)["sha256"]
    try:
        with open(seal_path + ".sha256", encoding="utf-8") as f:
            side = f.read().split()[0]
    except (OSError, IndexError):
        side = ""
    if side == digest:
        out.append(tr("seal.json integro (sha256 {x}…)", x=digest[:16]))
    else:
        ok = False
        out.append(tr("seal.json NON coincide con seal.json.sha256"))
    seal = _read_json(seal_path)
    audit_path = os.path.join(case_root, AUDIT_FILE)
    progress(tr("verifico il registro di audit…"))
    try:
        chain_ok, chain_text = custody.verify(audit_path)
    except (OSError, ValueError) as e:
        chain_ok, chain_text = False, tr("non leggibile: {e}", e=e)
    ok &= chain_ok
    out.append((tr("registro di audit integro: ") if chain_ok else tr("registro di audit ALTERATO: ")) + chain_text)
    audit = read_audit(case_root)
    sealed_rows = [i for i, r in enumerate(audit) if r.get("event") == "caso_sigillato"]
    if not sealed_rows:
        ok = False
        out.append(tr("nel registro manca la riga del sigillo"))
    else:
        i = sealed_rows[-1]
        r = audit[i]
        if r.get("seal_sha256") != digest:
            ok = False
            out.append(tr("l'impronta di seal.json nel registro NON coincide"))
        if i != len(audit) - 1:
            ok = False
            out.append(tr("{x} righe aggiunte al registro DOPO il sigillo", x=len(audit) - 1 - i))
        if i != seal.get("audit_lines_before_seal"):
            ok = False
            out.append(tr("il numero di righe del registro prima del sigillo non coincide"))
        if i > 0 and audit[i - 1].get("hash", "") != seal.get("audit_head", ""):
            ok = False
            out.append(tr("l'ultima impronta del registro prima del sigillo non coincide"))
    # marca temporale di seal.json (casi sigillati da WebSnex 1.0.2 con la marca attiva)
    noted = (audit[sealed_rows[-1]].get("seal_timestamp") or {}) if sealed_rows else {}
    kind = tr("marca temporale di seal.json")
    if os.path.isfile(seal_path + pki.TSR_SUFFIX):
        progress(tr("verifico {kind}…", kind=kind))
        r = pki.verify_timestamp(seal_path)
        if r.get("ok") is False:
            ok = False
        elif noted.get("tsr_sha256") and noted["tsr_sha256"] != r.get("tsr_sha256"):
            ok = False
            out.append(tr("{kind}: il file .tsr NON è quello annotato nel registro", kind=kind))
        out.append(pki.describe_check(kind, r))
        anchor = pki.describe_anchor(kind, r)
        if anchor:
            out.append(anchor)
    elif noted.get("tsr_sha256"):
        ok = False
        out.append(tr("{kind} MANCANTE (era presente al sigillo)", kind=kind))
    else:
        out.append(tr("seal.json senza marca temporale (TSA non attiva o non raggiungibile al sigillo, o caso "
                      "sigillato con una versione precedente): data del sigillo non certificata da terzi"))
    listed = {f["file"]: f for f in seal.get("files", [])}
    changed, missing = [], []
    for n, (rel, item) in enumerate(listed.items(), 1):
        if n % 50 == 1:
            progress(tr("ricalcolo le impronte dei file ({n}/{n_listed})…", n=n, n_listed=len(listed)))
        p = os.path.join(case_root, rel.replace("/", os.sep))
        if not os.path.isfile(p):
            missing.append(rel)
        elif custody.file_hashes(p)["sha256"] != item.get("sha256"):
            changed.append(rel)
    extra = [rel for rel in _case_files(case_root) if rel not in listed]
    if changed or missing or extra:
        ok = False
    out.append(tr("{x} file su {n_listed} con impronta coincidente", x=len(listed) - len(changed) - len(missing), n_listed=len(listed)))
    out += [tr("MODIFICATO: {r}", r=r) for r in changed] + [tr("MANCANTE: {r}", r=r) for r in missing] + \
           [tr("AGGIUNTO dopo il sigillo: {r}", r=r) for r in extra]
    # marca temporale e firma dei manifest di sessione, ricontrollate crittograficamente
    for s in seal.get("sessions", []):
        sid = str(s.get("session", ""))
        mpath = os.path.join(case_root, sid, "manifest.json")
        for suffix, kind, fn in ((pki.TSR_SUFFIX, tr("marca temporale"), pki.verify_timestamp),
                                 (pki.P7S_SUFFIX, tr("firma"), pki.verify_signature)):
            if os.path.isfile(mpath + suffix):
                progress(tr("verifico {kind} del manifest della sessione {sid}…", kind=kind, sid=sid))
                r = fn(mpath)
                if r.get("ok") is False:
                    ok = False
                out.append(tr("sessione {sid}: ", sid=sid) + pki.describe_check(kind, r))
                anchor = pki.describe_anchor(kind, r)
                if anchor:
                    out.append(tr("sessione {sid}: ", sid=sid) + anchor)
            elif s.get("manifest_timestamp" if suffix == pki.TSR_SUFFIX else "manifest_signature"):
                ok = False
                out.append(tr("sessione {sid}: {kind} del manifest MANCANTE (era presente al sigillo)", sid=sid, kind=kind))
    return ok, out


def _pdf_text(path: str) -> str | None:
    """Testo di un PDF senza spazi né a capo (per cercarvi un'impronta), None se non leggibile."""
    try:
        from pypdf import PdfReader
        return "".join("".join((pg.extract_text() or "").split()) for pg in PdfReader(path).pages).lower()
    except Exception:  # noqa: BLE001 - pypdf mancante o PDF non leggibile
        return None


def _sidecar(path: str) -> str:
    try:
        with open(path + ".sha256", encoding="utf-8") as f:
            return f.read().split()[0].lower()
    except (OSError, IndexError):
        return ""


def _find_case_root(folder: str) -> str:
    """La cartella con seal.json: quella data o una sua sottocartella (fino a due livelli)."""
    for root, dirs, names in os.walk(folder):
        if SEAL_FILE in names or AUDIT_FILE in names:
            return root
        if os.path.relpath(root, folder).count(os.sep) >= 1:
            dirs[:] = []
    return ""


def _uncovered(case_root: str) -> list[str]:
    """File delle sessioni non elencati nel manifest della loro sessione (quindi non coperti da marca e firma)."""
    out = []
    for name in sorted(os.listdir(case_root)):
        folder = os.path.join(case_root, name)
        mpath = os.path.join(folder, "manifest.json")
        if not os.path.isfile(mpath):
            continue
        listed = {str(i.get("file", "")) for i in _read_json(mpath).get("files", [])}
        for root, dirs, names in os.walk(folder):
            dirs[:] = [d for d in dirs if os.path.join(root, d) != os.path.join(folder, "profile")]
            for n in names:
                rel = os.path.relpath(os.path.join(root, n), folder).replace(os.sep, "/")
                if rel not in listed and not rel.startswith("manifest.json"):
                    out.append(f"{name}/{rel}")
    return out


def verify_received(path: str, work_dir: str, progress: Callable[[str], None] = lambda _t: None) -> tuple[bool, list[str]]:
    """Verifica, senza rete, un caso sigillato ricevuto da un altro operatore: lo zip esportato (con accanto, se
    ci sono, .sha256, attestazione di esportazione in PDF e archivio.json) oppure la cartella del caso.
    Nulla viene scritto accanto ai file ricevuti: lo zip si estrae in una cartella temporanea, poi cancellata.
    Controlli: impronta dello zip, impronte nell'attestazione, sigillo (seal.json, registro di audit a catena,
    impronta di ogni file), manifest di ogni sessione con firma CMS e marca temporale RFC 3161 ricontrollate
    crittograficamente e collegate, se possibile, a una radice fidata presente sul computer."""
    out = [tr("Verifica eseguita su questo computer, senza alcun accesso alla rete."), ""]
    ok = True
    tmp = ""
    path = os.path.normpath(path)
    try:
        if os.path.isfile(path) and path.lower().endswith(".zip"):
            progress(tr("calcolo l'impronta dello zip…"))
            digest = custody.file_hashes(path)["sha256"]
            out.append(tr("Zip: {name}", name=os.path.basename(path)))
            out.append(tr("SHA-256 dello zip: {digest}", digest=digest))
            side = _sidecar(path)
            if not side:
                out.append(tr("⚠ manca {x}: confronta l'impronta con quella comunicata dal mittente",
                              x=os.path.basename(path) + ".sha256"))
            elif side == digest:
                out.append(tr("✓ coincide con {x}", x=os.path.basename(path) + ".sha256"))
            else:
                ok = False
                out.append(tr("✗ NON coincide con {x} ({side})", x=os.path.basename(path) + ".sha256", side=side))
            card = _read_json(path[:-4] + "." + ARCHIVE_INFO)
            if card.get("zip_sha256"):
                good = str(card["zip_sha256"]).lower() == digest
                ok &= good
                out.append((tr("✓ coincide con la scheda dell'archivio") if good
                            else tr("✗ NON coincide con la scheda dell'archivio")))
            pdf = path[:-4] + "-esportazione.pdf"
            pdf_text = None
            if os.path.isfile(pdf):
                pdf_text = _pdf_text(pdf)
                if pdf_text is None:
                    out.append(tr("⚠ attestazione di esportazione non leggibile: confronta a vista l'impronta "
                                  "stampata con quella qui sopra"))
                elif digest in pdf_text:
                    out.append(tr("✓ l'impronta dello zip compare nell'attestazione di esportazione ({x})",
                                  x=os.path.basename(pdf)))
                else:
                    ok = False
                    out.append(tr("✗ l'impronta dello zip NON compare nell'attestazione di esportazione ({x})",
                                  x=os.path.basename(pdf)))
                pside = _sidecar(pdf)
                if pside:
                    good = pside == custody.file_hashes(pdf)["sha256"]
                    ok &= good
                    out.append(tr("✓ attestazione integra (coincide con il suo .sha256)") if good
                               else tr("✗ l'attestazione NON coincide con il suo .sha256"))
            else:
                out.append(tr("⚠ attestazione di esportazione non trovata accanto allo zip: confronta l'impronta "
                              "con quella stampata sull'attestazione ricevuta"))
            progress(tr("verifico lo zip contro seal.json…"))
            problems = _check_zip(path, progress)
            if problems:
                ok = False
                out += [tr("✗ contenuto dello zip NON coincidente con seal.json")] + problems
                return False, out
            out.append(tr("✓ contenuto dello zip coincidente con seal.json, file per file"))
            os.makedirs(work_dir, exist_ok=True)
            tmp = os.path.join(work_dir, f"verifica-{digest[:12]}-{os.getpid()}")
            if os.path.exists(tmp):
                _rmtree(tmp)
            os.makedirs(tmp)
            progress(tr("estraggo lo zip in una cartella temporanea…"))
            with zipfile.ZipFile(path) as z:
                for name in z.namelist():
                    if name.startswith(("/", "\\")) or ".." in name.replace("\\", "/").split("/") or ":" in name:
                        raise RuntimeError(tr("nome non valido nell'archivio: {name}", name=name))
                z.extractall(tmp)
            case_root = _find_case_root(tmp)
        else:
            folder = os.path.dirname(path) if os.path.isfile(path) else path
            case_root = _find_case_root(folder)
            pdf_text = None
            out.append(tr("Cartella del caso: {x}", x=case_root or folder))
        if not case_root or not is_sealed(case_root):
            return False, out + [tr("✗ non è un caso sigillato di WebSnex (manca seal.json)")]
        seal_digest = custody.file_hashes(os.path.join(case_root, SEAL_FILE))["sha256"]
        out.append(tr("SHA-256 di seal.json: {digest}", digest=seal_digest))
        if pdf_text:
            good = seal_digest in pdf_text
            ok &= good
            out.append(tr("✓ l'impronta di seal.json compare nell'attestazione di esportazione") if good
                       else tr("✗ l'impronta di seal.json NON compare nell'attestazione di esportazione"))
        out.append("")
        logs_ok, lines = check_logs(case_root, progress)
        ok &= logs_ok
        out += lines
        extra = _uncovered(case_root)
        if extra:
            out += ["", tr("⚠ file delle sessioni non elencati nel manifest della sessione (coperti dal solo "
                           "sigillo del caso, non da firma e marca temporale):")] + [f"   {x}" for x in extra]
        if os.path.isfile(os.path.join(case_root, SEAL_FILE + pki.TSR_SUFFIX)):
            out += ["", tr("Limiti: senza rete non si controlla la revoca dei certificati (CRL/OCSP). La marca "
                           "temporale di seal.json copre report, registro di audit fino al sigillo e impronta di "
                           "ogni file; firma e marca temporale dei manifest coprono le prove di ogni sessione.")]
        else:
            out += ["", tr("Limiti: senza rete non si controlla la revoca dei certificati (CRL/OCSP); seal.json, i "
                           "report e il registro di audit sono protetti da impronte e catena di hash, mentre firma e "
                           "marca temporale coprono il manifest di ogni sessione.")]
        return ok, out
    finally:
        if tmp:
            try:
                _rmtree(tmp)
            except OSError:
                pass


def check_logs(case_root: str, progress: Callable[[str], None] = lambda _t: None) -> tuple[bool, list[str]]:
    """Controlla tutti i registri del caso: catena del registro di audit, manifest (con marca temporale e
    firma) di ogni sessione e, se il caso è sigillato, il sigillo. Restituisce (tutto integro, righe di esito)."""
    out: list[str] = []
    check = verify_case(case_root, progress)
    ok = bool(check["chain_ok"]) and check["problems"] == 0
    sealed_sessions = {x.sid for x in load_case(case_root).sessions if x.seal}   # quelle con il manifest annotato
    out.append((tr("registro di audit integro: ") if check["chain_ok"] else tr("registro di audit ALTERATO: "))
               + str(check["chain"]))
    for m in check["manifests"]:
        sid = m.get("session", "")
        if m.get("deleted"):
            out.append(tr("sessione {sid}: eliminata dall'operatore (annotata nel registro)", sid=sid))
            continue
        if not m.get("manifest"):
            if sid in sealed_sessions:
                ok = False
                out.append("✗ " + tr("sessione {sid}: manifest MANCANTE (era annotato nel registro)", sid=sid))
            elif sid in check["open_sessions"]:
                out.append(tr("sessione {sid}: non chiusa, senza manifest", sid=sid))
            else:
                out.append(tr("sessione {sid}: chiusa senza manifest (opzione disattivata)", sid=sid))
            continue
        bad = len(m["changed"]) + len(m["missing"])
        line = tr("sessione {sid}: {x} file su {n} con impronta coincidente", sid=sid, x=m.get("ok", 0),
                  n=m.get("files", 0))
        if m.get("manifest_sha256_ok") is False:
            line += " · " + tr("il manifest NON coincide con il sigillo della sessione")
        out.append(line if not bad and m.get("manifest_sha256_ok") is not False else "✗ " + line)
        out += [tr("MODIFICATO: {r}", r=f"{sid}/{r}") for r in m["changed"]]
        out += [tr("MANCANTE: {r}", r=f"{sid}/{r}") for r in m["missing"]]
        for key, kind in (("timestamp", tr("marca temporale")), ("signature", tr("firma"))):
            if m.get(key):
                out.append(tr("sessione {sid}: ", sid=sid) + str(m[key].get("text") or kind))
    if check["open_sessions"]:
        out.append(tr("sessioni non chiuse: {x}", x=", ".join(check["open_sessions"])))
    if is_sealed(case_root):
        seal_ok, lines = verify_seal(case_root, progress)
        ok = ok and seal_ok
        out += ["", tr("Sigillo del caso:")] + lines
    return ok, out


# ====================================================================== registro dei casi, eliminazione, archivio
def _registry(base: str, operator: str, event: str, descr: str, **details) -> dict:
    """Annota un'operazione sui casi nel registro della cartella dei casi (catena di hash come audit.jsonl)."""
    os.makedirs(base, exist_ok=True)
    log = custody.Custody(os.path.join(base, REGISTRY_FILE))
    try:
        log.common = {"session": "", "operator": operator}
        return log.add(event, descr=descr, websnex_version=__version__, **details)
    finally:
        log.close()


def _rmtree(path: str) -> None:
    """Elimina una cartella anche con file di sola lettura (casi sigillati)."""
    def unlock(func, p, _exc):
        os.chmod(p, stat.S_IWRITE | stat.S_IREAD)
        func(p)
    shutil.rmtree(path, onerror=unlock)


def _summary(info: CaseInfo) -> dict:
    return {"case_number": info.number, "folder": info.folder, "case": info.case,
            "sessions": [{"session": s.sid, "opened_utc": s.opened.get("utc", ""), "closed_utc": s.closed.get("utc", ""),
                          "evidence": len(s.evidence), **({"deleted_utc": s.deleted.get("utc", "")} if s.deleted else {})}
                         for s in info.sessions]}


def delete_case(case_root: str, operator: str) -> dict:
    """Elimina un caso aperto. Prima annota nel registro dei casi che cosa c'era (impronta del registro di audit
    compresa), poi cancella la cartella. Un caso sigillato non si elimina: si archivia."""
    ensure_open(case_root)
    base = os.path.dirname(os.path.normpath(case_root))
    info = load_case(case_root)
    files = _case_files(case_root)
    size = sum(os.path.getsize(os.path.join(case_root, f.replace("/", os.sep))) for f in files)
    audit_path = os.path.join(case_root, AUDIT_FILE)
    audit = read_audit(case_root)
    entry = _registry(base, operator, "caso_eliminato",
                      tr("caso {number} eliminato ({n_sessions} sessioni, {n_files} file)", number=info.number, n_sessions=len(info.sessions), n_files=len(files)),
                      **_summary(info), files=len(files), bytes=size, path=case_root,
                      audit_lines=len(audit), audit_head=audit[-1].get("hash", "") if audit else "",
                      audit_sha256=custody.file_hashes(audit_path)["sha256"] if os.path.isfile(audit_path) else "")
    _rmtree(case_root)
    return entry


def _zip_case(case_root: str, zip_path: str, progress: Callable[[str], None]) -> int:
    folder = os.path.basename(os.path.normpath(case_root))
    names = []
    for root, dirs, files in os.walk(case_root):
        dirs.sort()
        for n in sorted(files):
            names.append(os.path.relpath(os.path.join(root, n), case_root).replace(os.sep, "/"))
    tmp = zip_path + ".part"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as z:
        for i, rel in enumerate(names, 1):
            if i % 20 == 1:
                progress(tr("comprimo i file ({i}/{n_names})…", i=i, n_names=len(names)))
            z.write(os.path.join(case_root, rel.replace("/", os.sep)), f"{folder}/{rel}")
    os.replace(tmp, zip_path)
    return len(names)


def _check_zip(zip_path: str, progress: Callable[[str], None] = lambda _t: None) -> list[str]:
    """Rilegge lo zip e confronta ogni file con l'impronta scritta nel seal.json contenuto: [] se tutto coincide."""
    import hashlib

    problems = []
    with zipfile.ZipFile(zip_path) as z:
        names = z.namelist()
        if not names:
            return [tr("archivio vuoto")]
        folder = names[0].split("/", 1)[0]
        try:
            seal = json.loads(z.read(f"{folder}/{SEAL_FILE}").decode("utf-8"))
        except (KeyError, ValueError):
            return [tr("seal.json mancante o illeggibile nell'archivio")]
        listed = {f["file"]: f.get("sha256") for f in seal.get("files", [])}
        present = {n.split("/", 1)[1] for n in names if "/" in n and not n.endswith("/")}
        for i, (rel, want) in enumerate(listed.items(), 1):
            if i % 50 == 1:
                progress(tr("verifico l'archivio ({i}/{n_listed})…", i=i, n_listed=len(listed)))
            if rel not in present:
                problems.append(tr("MANCANTE nell'archivio: {rel}", rel=rel))
                continue
            h = hashlib.sha256()
            with z.open(f"{folder}/{rel}") as f:
                for chunk in iter(lambda: f.read(1 << 20), b""):
                    h.update(chunk)
            if h.hexdigest() != want:
                problems.append(tr("DIVERSO nell'archivio: {rel}", rel=rel))
        for must in (AUDIT_FILE, SEAL_FILE, SEAL_FILE + ".sha256"):
            if must not in present:
                problems.append(tr("MANCANTE nell'archivio: {must}", must=must))
        extra = present - set(listed) - {AUDIT_FILE, SEAL_FILE, *SEAL_SIDE_FILES}
        problems += [tr("IN PIU' nell'archivio: {x}", x=x) for x in sorted(extra)]
    return problems


def _write_sha(path: str) -> str:
    digest = custody.file_hashes(path)["sha256"]
    with open(path + ".sha256", "w", encoding="utf-8") as f:
        f.write(f"{digest}  {os.path.basename(path)}\n")
    return digest


def archive_case(case_root: str, operator: str, progress: Callable[[str], None] = lambda _t: None) -> dict:
    """Archivia un caso sigillato: verifica del sigillo, zip, rilettura dello zip contro seal.json, impronta dello
    zip, scheda archivio.json con le informazioni di base; poi la cartella del caso viene tolta dall'elenco."""
    if not is_sealed(case_root):
        raise RuntimeError(tr("Si archiviano solo i casi chiusi e sigillati."))
    base = os.path.dirname(os.path.normpath(case_root))
    info = load_case(case_root)
    ok, lines = verify_seal(case_root, progress)
    if not ok:
        raise RuntimeError(tr("Il sigillo del caso non è integro, archiviazione annullata: ") + "; ".join(lines[:6]))
    utc, local = custody.now()
    stamp = utc[:19].replace("-", "").replace(":", "").replace("T", "-")
    dest = os.path.join(base, ARCHIVE_DIR, info.folder)
    if os.path.exists(dest):
        dest += "-" + stamp
    os.makedirs(dest)
    zip_path = os.path.join(dest, info.folder + ".zip")
    try:
        n = _zip_case(case_root, zip_path, progress)
        problems = _check_zip(zip_path, progress)
        if problems:
            raise RuntimeError(tr("lo zip non coincide con il caso: ") + "; ".join(problems[:6]))
        progress(tr("calcolo l'impronta dello zip…"))
        digest = _write_sha(zip_path)
    except Exception:
        _rmtree(dest)
        raise
    with open(os.path.join(case_root, SEAL_FILE + ".sha256"), encoding="utf-8") as f:
        seal_sha = f.read().split()[0]
    card = {
        "type": "websnex-case-archive", "websnex_version": __version__, **_summary(info),
        "sealed_utc": info.seal.get("sealed_utc", ""), "sealed_local": info.seal.get("sealed_local", ""),
        "sealed_by": info.seal.get("operator", ""), "seal_sha256": seal_sha,
        "reports": [r for r in info.seal.get("reports", []) if str(r.get("file", "")).endswith(".pdf")],
        "files": n, "zip": os.path.basename(zip_path), "zip_size": os.path.getsize(zip_path), "zip_sha256": digest,
        "archived_utc": utc, "archived_local": local, "archived_by": operator, "original_path": case_root,
        "verification": lines,
    }
    with open(os.path.join(dest, ARCHIVE_INFO), "w", encoding="utf-8") as f:
        json.dump(card, f, indent=1, ensure_ascii=False)
    _write_sha(os.path.join(dest, ARCHIVE_INFO))
    _registry(base, operator, "caso_archiviato", tr("caso {number} archiviato: {zip} sha256 {digest}", number=info.number, zip=card['zip'], digest=digest),
              case_number=info.number, folder=info.folder, archive=os.path.relpath(dest, base).replace(os.sep, "/"),
              zip_sha256=digest, zip_size=card["zip_size"], seal_sha256=seal_sha, files=n)
    progress(tr("tolgo il caso dall'elenco…"))
    _rmtree(case_root)
    card["dir"] = dest
    return card


def list_archive(base: str) -> list[dict]:
    out = []
    root = os.path.join(base, ARCHIVE_DIR)
    try:
        names = os.listdir(root)
    except OSError:
        return out
    for n in names:
        card = _read_json(os.path.join(root, n, ARCHIVE_INFO))
        if card:
            card["dir"] = os.path.join(root, n)
            out.append(card)
    out.sort(key=lambda c: str(c.get("archived_utc", "")), reverse=True)
    return out


def verify_archive(card: dict, progress: Callable[[str], None] = lambda _t: None) -> tuple[bool, list[str]]:
    zip_path = os.path.join(card["dir"], card.get("zip", ""))
    if not os.path.isfile(zip_path):
        return False, [tr("zip mancante: {zip_path}", zip_path=zip_path)]
    progress(tr("calcolo l'impronta dello zip…"))
    digest = custody.file_hashes(zip_path)["sha256"]
    out, ok = [], True
    try:
        with open(zip_path + ".sha256", encoding="utf-8") as f:
            side = f.read().split()[0]
    except (OSError, IndexError):
        side = ""
    if digest == card.get("zip_sha256") and digest == side:
        out.append(tr("zip integro: sha256 {digest}", digest=digest))
    else:
        ok = False
        out.append(tr("impronta dello zip NON coincide (oggi {digest}, annotata {zip_sha256})", digest=digest, zip_sha256=card.get('zip_sha256')))
    problems = _check_zip(zip_path, progress)
    ok &= not problems
    out.append(tr("contenuto coincidente con seal.json, file per file") if not problems else tr("contenuto NON coincidente"))
    return ok, out + problems


def open_archive(card: dict, work_dir: str, progress: Callable[[str], None] = lambda _t: None) -> str:
    """Estrae lo zip (dopo averne verificato l'impronta) in una cartella di consultazione; restituisce la cartella
    del caso estratto. L'archivio non viene toccato."""
    zip_path = os.path.join(card["dir"], card.get("zip", ""))
    digest = card.get("zip_sha256", "")
    target = os.path.join(work_dir, "consultazione-archivio", f"{card.get('folder', 'caso')}-{digest[:12]}")
    root = os.path.join(target, str(card.get("folder", "")))
    if os.path.isfile(os.path.join(target, ".estratto")):
        return root
    progress(tr("verifico l'impronta dello zip…"))
    if custody.file_hashes(zip_path)["sha256"] != digest:
        raise RuntimeError(tr("l'impronta dello zip non coincide con quella annotata: archivio alterato"))
    if os.path.exists(target):
        _rmtree(target)
    os.makedirs(target)
    progress(tr("estraggo l'archivio per la consultazione…"))
    with zipfile.ZipFile(zip_path) as z:
        for name in z.namelist():
            if name.startswith(("/", "\\")) or ".." in name.replace("\\", "/").split("/") or ":" in name:
                raise RuntimeError(tr("nome non valido nell'archivio: {name}", name=name))
        z.extractall(target)
    with open(os.path.join(target, ".estratto"), "w", encoding="utf-8") as f:
        f.write(digest)
    return root


def export_case(base: str, operator: str, dest_dir: str, case_root: str = "", card: dict | None = None,
                progress: Callable[[str], None] = lambda _t: None, settings: Settings | None = None) -> tuple[str, str]:
    """Esporta in dest_dir lo zip del caso con il suo .sha256 (e archivio.json, se archiviato) e, con `settings`,
    l'attestazione di esportazione in PDF (intestazione dell'ente, zip, impronta, date).
    Da un caso sigillato lo zip si crea ora; da un archivio si copia e si verifica la copia. (zip, sha256)"""
    from . import report

    if card:
        src = os.path.join(card["dir"], card.get("zip", ""))
        dest = os.path.join(dest_dir, os.path.basename(src))
        if os.path.exists(dest):
            raise FileExistsError(tr("Esiste già {dest}", dest=dest))
        progress(tr("copio lo zip…"))
        shutil.copyfile(src, dest)
        digest = _write_sha(dest)
        if digest != card.get("zip_sha256"):
            os.remove(dest)
            raise RuntimeError(tr("la copia dello zip non coincide con l'originale"))
        info_src = os.path.join(card["dir"], ARCHIVE_INFO)
        if os.path.isfile(info_src):
            shutil.copyfile(info_src, os.path.join(dest_dir, os.path.basename(src)[:-4] + "." + ARCHIVE_INFO))
        number = card.get("case_number", "")
        sheet = {"case": card.get("case"), "created_utc": card.get("archived_utc", ""),
                 "created_local": card.get("archived_local", ""), "origin": tr("archivio dei casi: {src}", src=src),
                 "seal_sha256": card.get("seal_sha256", ""), "sealed_local": card.get("sealed_local", ""),
                 "files": card.get("files", ""),
                 "verification": tr("copia identica all'originale dell'archivio (stessa impronta SHA-256)")}
    else:
        if not is_sealed(case_root):
            raise RuntimeError(tr("Si esportano solo i casi sigillati."))
        info = load_case(case_root)
        dest = os.path.join(dest_dir, info.folder + ".zip")
        if os.path.exists(dest):
            raise FileExistsError(tr("Esiste già {dest}", dest=dest))
        _zip_case(case_root, dest, progress)
        problems = _check_zip(dest, progress)
        if problems:
            os.remove(dest)
            raise RuntimeError(tr("lo zip non coincide con il caso: ") + "; ".join(problems[:6]))
        digest = _write_sha(dest)
        number = info.number
        created_utc, created_local = custody.now()
        with open(os.path.join(case_root, SEAL_FILE + ".sha256"), encoding="utf-8") as f:
            seal_sha = f.read().split()[0]
        with zipfile.ZipFile(dest) as z:
            n_files = len([x for x in z.namelist() if not x.endswith("/")])
        sheet = {"case": info.case, "created_utc": created_utc, "created_local": created_local,
                 "origin": tr("caso sigillato: {case_root}", case_root=case_root), "seal_sha256": seal_sha,
                 "sealed_local": info.seal.get("sealed_local", ""), "files": n_files,
                 "verification": tr("zip riletto file per file: ogni impronta coincide con seal.json")}
    pdf = ""
    if settings is not None:
        progress(tr("creo l'attestazione di esportazione in PDF…"))
        exp_utc, exp_local = custody.now()
        pdf = report.export_sheet(dest[:-4] + "-esportazione.pdf", settings, {
            **sheet, "case_number": number, "zip_name": os.path.basename(dest), "zip_path": dest,
            "zip_size": os.path.getsize(dest), "sha256": digest, "exported_utc": exp_utc,
            "exported_local": exp_local, "operator": operator})
        _write_sha(pdf)
    _registry(base, operator, "caso_esportato", tr("caso {number} esportato in {dest} sha256 {digest}", number=number, dest=dest, digest=digest),
              case_number=number, export=dest, zip_sha256=digest, zip_size=os.path.getsize(dest),
              sheet=pdf, sheet_sha256=custody.file_hashes(pdf)["sha256"] if pdf else "")
    return dest, digest


def delete_session(case_root: str, sid: str, operator: str, reason: str = "") -> dict:
    """Elimina una sessione di un caso aperto senza toccare le righe gia' scritte nel registro di audit: in coda
    si aggiunge la riga "sessione_eliminata" con l'elenco e l'impronta di ogni file che c'era, l'impronta del
    manifest e l'ultima impronta delle righe della sessione; poi si cancella la cartella della sessione.
    La catena di hash resta integra e i report mostrano la sessione come eliminata."""
    ensure_open(case_root)
    info = load_case(case_root)
    s = next((x for x in info.sessions if x.sid == sid), None)
    if not s:
        raise ValueError(tr("Sessione {sid} non trovata nel registro del caso.", sid=sid))
    if s.deleted:
        raise ValueError(tr("La sessione {sid} è già stata eliminata.", sid=sid))
    folder = os.path.join(case_root, sid)
    if os.path.normpath(os.path.dirname(os.path.normpath(folder))) != os.path.normpath(case_root):
        raise ValueError(tr("Nome di sessione non valido."))
    files, size = [], 0
    if os.path.isdir(folder):
        for root, dirs, names in os.walk(folder):
            dirs.sort()
            for n in sorted(names):
                p = os.path.join(root, n)
                rel = os.path.relpath(p, case_root).replace(os.sep, "/")
                n_bytes = os.path.getsize(p)
                size += n_bytes
                files.append({"file": rel, "size": n_bytes, **custody.file_hashes(p)})
    mpath = os.path.join(folder, "manifest.json")
    sess_rows = [r for r in s.rows if r.get("event") != "sessione_eliminata"]
    log = custody.Custody(os.path.join(case_root, AUDIT_FILE))
    try:
        log.common = {"session": "", "operator": operator}
        entry = log.add("sessione_eliminata",
                        descr=tr("sessione {sid} eliminata dall'operatore ({n_files} file, {size} byte)", sid=sid, n_files=len(files), size=size)
                              + (f": {reason}" if reason else ""),
                        deleted_session=sid, reason=reason, session_uuid=s.opened.get("session_uuid", ""),
                        opened_utc=s.opened.get("utc", ""), closed_utc=s.closed.get("utc", ""),
                        evidence=len(s.evidence), audit_rows=len(sess_rows),
                        audit_last_hash=sess_rows[-1].get("hash", "") if sess_rows else "",
                        manifest_sha256=custody.file_hashes(mpath)["sha256"] if os.path.isfile(mpath) else "",
                        files_deleted=files, bytes=size)
    finally:
        log.close()
    if os.path.isdir(folder):
        _rmtree(folder)
    return entry
