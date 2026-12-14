# WebSnex — marca temporale RFC 3161 e firma CMS del manifest.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Marca temporale RFC 3161 e firma CMS/PKCS#7 staccata del manifest di sessione.

    manifest.json.tsr   risposta della TSA (TimeStampResp, DER) sull'impronta SHA-256 di manifest.json
    manifest.json.p7s   firma CMS staccata (SignedData DER) di manifest.json con il certificato dell'operatore

Entrambi i file si verificano anche senza WebSnex:

    openssl ts -verify -data manifest.json -in manifest.json.tsr -CAfile <radice della TSA>
    openssl cms -verify -binary -inform DER -in manifest.json.p7s -content manifest.json -CAfile <radice> -purpose any

Librerie (licenze permissive): cryptography (Apache-2.0 / BSD-3-Clause) per le chiavi, il PKCS#12, la firma e
la verifica crittografica; asn1crypto (MIT) per leggere e costruire le strutture ASN.1 (TSP, CMS).
La password del certificato non viene mai scritta: resta in memoria solo il tempo di aprire il file .p12/.pfx.
"""
from __future__ import annotations

import hashlib
import os
import re
import secrets
import urllib.error
import time
import urllib.request
from datetime import datetime, timezone

from . import __version__
from .i18n import tr

try:  # le dipendenze sono facoltative: senza, WebSnex funziona ma non marca e non firma
    from asn1crypto import cms as _cms
    from asn1crypto import tsp as _tsp
    from cryptography import x509
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec, ed448, ed25519, padding, rsa
    from cryptography.hazmat.primitives.serialization import pkcs7, pkcs12
    from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID
    _IMPORT_ERROR = ""
except ImportError as _e:  # pragma: no cover - dipende dall'installazione
    _IMPORT_ERROR = str(_e)

TSR_SUFFIX = ".tsr"
P7S_SUFFIX = ".p7s"
USER_AGENT = f"WebSnex/{__version__}"
HASHES = {"sha256": hashlib.sha256, "sha384": hashlib.sha384, "sha512": hashlib.sha512, "sha1": hashlib.sha1,
          "sha224": hashlib.sha224}


class PkiError(RuntimeError):
    def __init__(self, text: str, retriable: bool = False) -> None:
        super().__init__(text)
        self.retriable = retriable          # guasto passeggero del servizio (5xx, rete): ha senso riprovare


# TSA pubbliche e gratuite usate come riserva se quella principale non risponde
DEFAULT_TSA_FALLBACK = "https://timestamp.sectigo.com http://timestamp.digicert.com"


def tsa_list(primary: str, fallback: str = "") -> list[str]:
    """La TSA principale e quelle di riserva (separate da spazi, virgole o a capo), senza doppioni."""
    out = []
    for u in [primary] + re.split(r"[\s,;]+", fallback or ""):
        u = (u or "").strip()
        if u and u not in out:
            out.append(u)
    return out


def available() -> tuple[bool, str]:
    """(librerie presenti, motivo se mancano)."""
    if _IMPORT_ERROR:
        return False, (tr("mancano le librerie per marca temporale e firma (") + _IMPORT_ERROR + tr("): "
                       "installa con  pip install -r requirements.txt"))
    return True, ""


def _need() -> None:
    ok, why = available()
    if not ok:
        raise PkiError(why)


def _read(path: str) -> bytes:
    with open(path, "rb") as f:
        return f.read()


def _utc(dt) -> str:
    if dt is None:
        return ""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def _local(dt) -> str:
    if dt is None:
        return ""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone().strftime("%Y-%m-%d %H:%M:%S %z")


# ====================================================================== certificati
def _name(name, short: bool = False) -> str:
    try:
        cn = name.get_attributes_for_oid(NameOID.COMMON_NAME)
        if short and cn:
            return str(cn[0].value)
        return name.rfc4514_string()
    except Exception:  # noqa: BLE001
        return str(name)


def _not_before(c):
    return getattr(c, "not_valid_before_utc", None) or c.not_valid_before.replace(tzinfo=timezone.utc)


def _not_after(c):
    return getattr(c, "not_valid_after_utc", None) or c.not_valid_after.replace(tzinfo=timezone.utc)


def cert_info(c) -> dict:
    """Identità di un certificato X.509 (cryptography) in forma leggibile."""
    info = {
        "subject": _name(c.subject), "subject_cn": _name(c.subject, True),
        "issuer": _name(c.issuer), "issuer_cn": _name(c.issuer, True),
        "serial": format(c.serial_number, "x"),
        "not_before_utc": _utc(_not_before(c)), "not_after_utc": _utc(_not_after(c)),
        "sha256_fingerprint": c.fingerprint(hashes.SHA256()).hex(),
        "self_signed": c.subject == c.issuer,
    }
    try:
        emails = c.subject.get_attributes_for_oid(NameOID.EMAIL_ADDRESS)
        if emails:
            info["email"] = str(emails[0].value)
    except Exception:  # noqa: BLE001
        pass
    pub = c.public_key()
    if isinstance(pub, rsa.RSAPublicKey):
        info["key"] = f"RSA {pub.key_size} bit"
    elif isinstance(pub, ec.EllipticCurvePublicKey):
        info["key"] = f"EC {pub.curve.name}"
    elif isinstance(pub, ed25519.Ed25519PublicKey):
        info["key"] = "Ed25519"
    elif isinstance(pub, ed448.Ed448PublicKey):
        info["key"] = "Ed448"
    return info


def _verify_sig(pub, sig: bytes, data: bytes, sig_algo: str, hash_name: str, pss_params=None) -> None:
    """Verifica crittografica; solleva InvalidSignature o PkiError."""
    h = getattr(hashes, hash_name.upper())() if hash_name else None
    if isinstance(pub, rsa.RSAPublicKey):
        if sig_algo == "rsassa_pss":
            mgf_hash = h
            salt = padding.PSS.AUTO
            if pss_params is not None:
                try:
                    mgf_hash = getattr(hashes, pss_params["mask_gen_algorithm"]["parameters"]["algorithm"]
                                       .native.upper())()
                    salt = int(pss_params["salt_length"].native)
                except Exception:  # noqa: BLE001
                    pass
            pub.verify(sig, data, padding.PSS(mgf=padding.MGF1(mgf_hash), salt_length=salt), h)
        else:
            pub.verify(sig, data, padding.PKCS1v15(), h)
    elif isinstance(pub, ec.EllipticCurvePublicKey):
        pub.verify(sig, data, ec.ECDSA(h))
    elif isinstance(pub, (ed25519.Ed25519PublicKey, ed448.Ed448PublicKey)):
        pub.verify(sig, data)
    else:
        raise PkiError(tr("tipo di chiave non supportato"))


def _chain(signer, pool: list) -> list[dict]:
    """Catena del certificato fino dove arrivano i certificati inclusi: [{subject, verified}]."""
    out, cur, seen = [], signer, set()
    while cur is not None and cur.fingerprint(hashes.SHA256()) not in seen:
        seen.add(cur.fingerprint(hashes.SHA256()))
        if cur.subject == cur.issuer:
            try:
                cur.verify_directly_issued_by(cur)
                out.append({"subject": _name(cur.subject), "issuer": tr("radice autofirmata"), "verified": True})
            except Exception:  # noqa: BLE001
                out.append({"subject": _name(cur.subject), "issuer": "autofirmato", "verified": False})
            break
        issuer = next((p for p in pool if p.subject == cur.issuer and p is not cur), None)
        if issuer is None:
            out.append({"subject": _name(cur.subject), "issuer": _name(cur.issuer) + tr(" (non incluso)"),
                        "verified": None})
            break
        try:
            cur.verify_directly_issued_by(issuer)
            ok = True
        except Exception:  # noqa: BLE001
            ok = False
        out.append({"subject": _name(cur.subject), "issuer": _name(issuer.subject), "verified": ok})
        cur = issuer
    return out


def _signed_data_check(signed_data, econtent: bytes, want_ctype: str) -> dict:
    """Verifica un SignedData CMS: impronta del contenuto, attributi firmati, firma, certificato del firmatario."""
    infos = list(signed_data["signer_infos"])
    if not infos:
        raise PkiError(tr("nessun firmatario nel CMS"))
    si = infos[0]
    digest_name = si["digest_algorithm"]["algorithm"].native
    if digest_name not in HASHES:
        raise PkiError(tr("algoritmo di impronta non supportato: {digest_name}", digest_name=digest_name))
    pool = []
    for choice in signed_data["certificates"] or []:
        if choice.name == "certificate":
            pool.append(x509.load_der_x509_certificate(choice.chosen.dump()))
    sid = si["sid"]
    signer = None
    if sid.name == "issuer_and_serial_number":
        serial = sid.chosen["serial_number"].native
        issuer_der = sid.chosen["issuer"].dump()
        for c in pool:
            if c.serial_number == serial and c.issuer.public_bytes() == issuer_der:
                signer = c
                break
        if signer is None:
            signer = next((c for c in pool if c.serial_number == serial), None)
    else:
        ski = sid.chosen.native
        for c in pool:
            try:
                if c.extensions.get_extension_for_class(x509.SubjectKeyIdentifier).value.digest == ski:
                    signer = c
                    break
            except x509.ExtensionNotFound:
                pass
    if signer is None:
        raise PkiError(tr("il certificato del firmatario non è incluso"))
    attrs = si["signed_attrs"]
    signing_time = None
    if attrs is not None and len(attrs):
        md = ctype = None
        for a in attrs:
            t = a["type"].native
            if t == "message_digest":
                md = a["values"][0].native
            elif t == "content_type":
                ctype = a["values"][0].native
            elif t == "signing_time":
                signing_time = a["values"][0].native
        if md is None:
            raise PkiError(tr("manca l'attributo firmato message-digest"))
        if md != HASHES[digest_name](econtent).digest():
            raise PkiError(tr("l'impronta del contenuto non coincide con quella firmata"))
        if want_ctype and ctype and ctype != want_ctype:
            raise PkiError(tr("tipo di contenuto firmato inatteso: {ctype}", ctype=ctype))
        to_verify = b"\x31" + attrs.dump()[1:]        # gli attributi firmati si verificano come SET OF (RFC 5652 5.4)
    else:
        to_verify = econtent
    sig_algo = si["signature_algorithm"]["algorithm"].native
    try:
        algo_name = si["signature_algorithm"].signature_algo
    except Exception:  # noqa: BLE001
        algo_name = sig_algo
    params = si["signature_algorithm"]["parameters"] if algo_name == "rsassa_pss" else None
    try:
        _verify_sig(signer.public_key(), si["signature"].native, to_verify, algo_name, digest_name, params)
    except InvalidSignature:
        raise PkiError(tr("firma crittografica NON valida")) from None
    return {"signer": signer, "pool": pool, "digest_algorithm": digest_name, "signature_algorithm": algo_name,
            "signing_time": signing_time}


# ====================================================================== marca temporale RFC 3161
def _tsq(digest: bytes, nonce: int):
    return _tsp.TimeStampReq({
        "version": "v1",
        "message_imprint": {"hash_algorithm": {"algorithm": "sha256"}, "hashed_message": digest},
        "nonce": nonce, "cert_req": True,
    })


def timestamp(path: str, url: str, timeout: float = 30) -> dict:
    """Chiede alla TSA una marca temporale sull'impronta SHA-256 del file, la verifica e la salva in <file>.tsr.
    Restituisce i dati della marca (vedi verify_timestamp) con l'esito della verifica."""
    _need()
    if not url.lower().startswith(("https://", "http://")):
        raise PkiError(tr("indirizzo della TSA non valido: {url}", url=url))
    digest = hashlib.sha256(_read(path)).digest()
    nonce = secrets.randbits(63)
    req = urllib.request.Request(url, data=_tsq(digest, nonce).dump(), method="POST", headers={
        "Content-Type": "application/timestamp-query", "Accept": "application/timestamp-reply",
        "User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 - indirizzo scelto dall'operatore
            body = r.read(1 << 20)
            ctype = r.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        raise PkiError(tr("la TSA ha risposto HTTP {code}", code=e.code) + (tr(" (errore del servizio)") if e.code >= 500 else ""),
                       retriable=e.code >= 500 or e.code == 429) from None
    except urllib.error.URLError as e:
        raise PkiError(tr("TSA non raggiungibile: {reason}", reason=e.reason), retriable=True) from None
    except (TimeoutError, OSError) as e:
        raise PkiError(tr("TSA non raggiungibile: {e}", e=e), retriable=True) from None
    try:
        resp = _tsp.TimeStampResp.load(body)
        status = resp["status"]["status"].native
    except Exception as e:  # noqa: BLE001
        raise PkiError(tr("risposta della TSA non leggibile ({x}): {e}", x=ctype or 'senza tipo', e=e)) from None
    if status not in ("granted", "granted_with_mods"):
        text = resp["status"]["status_string"].native if resp["status"]["status_string"] else None
        raise PkiError(tr("la TSA ha rifiutato la richiesta: {status}", status=status) + (f" ({'; '.join(text)})" if text else ""))
    res = _check_tsr(resp, digest, nonce)
    if not res["ok"]:
        raise PkiError(tr("marca temporale ricevuta ma NON valida: ") + res["error"])
    out = path + TSR_SUFFIX
    with open(out, "wb") as f:
        f.write(body)
    res.update({"tsa_url": url, "file": os.path.basename(out),
                "tsr_sha256": hashlib.sha256(body).hexdigest(), "status": status})
    return res


def timestamp_any(path: str, urls: list[str], tries: int = 2, wait: float = 3.0,
                  log=lambda _t: None) -> tuple[dict, list[dict]]:
    """Prova le TSA in ordine, con un nuovo tentativo sui guasti passeggeri. Restituisce (marca, tentativi);
    se nessuna riesce solleva PkiError con l'elenco dei tentativi falliti in .attempts."""
    attempts: list[dict] = []
    for url in urls:
        for n in range(1, tries + 1):
            t0 = time.time()
            try:
                r = timestamp(path, url)
                attempts.append({"tsa_url": url, "try": n, "ok": True, "seconds": round(time.time() - t0, 2)})
                return r, attempts
            except PkiError as e:
                attempts.append({"tsa_url": url, "try": n, "ok": False, "error": str(e),
                                 "seconds": round(time.time() - t0, 2)})
                log(f"{url}: {e}")
                if not e.retriable:
                    break
                if n < tries:
                    time.sleep(wait * n)
    err = PkiError(tr("nessuna TSA ha rilasciato la marca: ") + "; ".join(
        f"{a['tsa_url']} ({a['error']})" for a in attempts if not a["ok"]))
    err.attempts = attempts
    raise err


def timestamp_audit(r: dict, rel: str, attempts: list[dict], late: bool = False) -> tuple[str, dict]:
    """(descrizione, campi) della riga di audit "marca_temporale" per una marca riuscita."""
    tsa = (r.get("tsa_certificate") or {}).get("subject_cn") or r.get("tsa_name", "")
    descr = ((tr("marca temporale RFC 3161 POSTICIPATA del manifest") if late else tr("marca temporale RFC 3161 del manifest"))
             + tr(": {gen_time_utc} ({tsa}, seriale {serial}), verificata  {rel}  sha256 {x}…", gen_time_utc=r['gen_time_utc'], tsa=tsa, serial=r['serial'], rel=rel, x=r['tsr_sha256'][:16]))
    fields = dict(file=rel, tsa_url=r.get("tsa_url", ""), tsr_sha256=r["tsr_sha256"], gen_time_utc=r["gen_time_utc"],
                  gen_time_local=r["gen_time_local"], serial=r["serial"], policy=r.get("policy", ""),
                  accuracy=r.get("accuracy", ""), hash_algorithm=r["hash_algorithm"],
                  hashed_message=r["hashed_message"], tsa_name=r.get("tsa_name", ""),
                  tsa_certificate=r.get("tsa_certificate", {}), chain=r.get("chain", []),
                  signature_algorithm=r.get("signature_algorithm", ""), verified=True,
                  attempts=attempts if len(attempts) > 1 else [])
    if late:
        fields["late"] = True
    return descr, fields


def _check_tsr(resp, digest: bytes, nonce: int | None = None) -> dict:
    res: dict = {"ok": False, "error": ""}
    try:
        token = resp["time_stamp_token"]
        if token is None or token["content_type"].native != "signed_data":
            raise PkiError(tr("la risposta non contiene un token di marca temporale"))
        sd = token["content"]
        eci = sd["encap_content_info"]
        if eci["content_type"].native != "tst_info":
            raise PkiError(tr("il token non contiene un TSTInfo"))
        econtent = eci["content"].contents
        tst = _tsp.TSTInfo.load(econtent)
        imprint = tst["message_imprint"]
        algo = imprint["hash_algorithm"]["algorithm"].native
        res.update({
            "gen_time_utc": _utc(tst["gen_time"].native), "gen_time_local": _local(tst["gen_time"].native),
            "serial": format(tst["serial_number"].native, "x"), "policy": tst["policy"].native,
            "hash_algorithm": algo, "hashed_message": imprint["hashed_message"].native.hex(),
        })
        if tst["accuracy"] is not None and tst["accuracy"].native:
            acc = {k: v for k, v in tst["accuracy"].native.items() if v}
            res["accuracy"] = ", ".join(f"{v} {k}" for k, v in acc.items())
        if tst["tsa"] is not None and tst["tsa"].native:
            res["tsa_name"] = str(tst["tsa"].chosen.human_friendly) if tst["tsa"].name == "directory_name" \
                else str(tst["tsa"].native)
        if algo != "sha256" or imprint["hashed_message"].native != digest:
            raise PkiError(tr("l'impronta marcata non coincide con quella del manifest"))
        if nonce is not None and (tst["nonce"].native if tst["nonce"] is not None else None) != nonce:
            raise PkiError(tr("il nonce della risposta non coincide con quello della richiesta"))
        chk = _signed_data_check(sd, econtent, "tst_info")
        tsa = chk["signer"]
        try:
            eku = tsa.extensions.get_extension_for_class(x509.ExtendedKeyUsage).value
            if ExtendedKeyUsageOID.TIME_STAMPING not in eku:
                raise PkiError(tr("il certificato della TSA non è abilitato alle marche temporali"))
        except x509.ExtensionNotFound:
            raise PkiError(tr("il certificato della TSA non dichiara l'uso per marche temporali")) from None
        gen = tst["gen_time"].native
        if gen.tzinfo is None:
            gen = gen.replace(tzinfo=timezone.utc)
        if not (_not_before(tsa) <= gen <= _not_after(tsa)):
            raise PkiError(tr("la marca è fuori dal periodo di validità del certificato della TSA"))
        res["tsa_certificate"] = cert_info(tsa)
        res["chain"] = _chain(tsa, chk["pool"])
        res["anchor"] = _anchor(tsa, chk["pool"])
        res["signature_algorithm"] = f'{chk["signature_algorithm"]} / {chk["digest_algorithm"]}'
        res["trust_note"] = (tr("firma della TSA verificata con il certificato incluso nel token; la fiducia nella "
                             "radice della TSA va confermata con il suo certificato pubblicato"))
        res["ok"] = True
    except PkiError as e:
        res["error"] = str(e)
    except Exception as e:  # noqa: BLE001 - struttura ASN.1 malformata
        res["error"] = tr("marca non leggibile: {e}", e=e)
    return res


def verify_timestamp(data_path: str, tsr_path: str | None = None) -> dict:
    """Verifica <file>.tsr sul file: {'ok': True/False/None, 'error', 'gen_time_utc', ...}.
    ok None = verifica impossibile (librerie mancanti)."""
    tsr_path = tsr_path or data_path + TSR_SUFFIX
    ok, why = available()
    if not ok:
        return {"ok": None, "error": why}
    try:
        body = _read(tsr_path)
        digest = hashlib.sha256(_read(data_path)).digest()
    except OSError as e:
        return {"ok": False, "error": tr("file non leggibile: {e}", e=e)}
    try:
        resp = _tsp.TimeStampResp.load(body)
        resp["status"]["status"].native          # forza la lettura
    except Exception:  # noqa: BLE001 - forse e' il solo token (ContentInfo), non la risposta intera
        try:
            resp = _tsp.TimeStampResp({"status": {"status": "granted"},
                                       "time_stamp_token": _cms.ContentInfo.load(body)})
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "error": tr("marca non leggibile: {e}", e=e)}
    res = _check_tsr(resp, digest)
    res["tsr_sha256"] = hashlib.sha256(body).hexdigest()
    return res


# ====================================================================== firma CMS
class Signer:
    """Certificato e chiave dell'operatore, aperti dal file PKCS#12 con la password (non conservata)."""

    def __init__(self, path: str, key, cert, extra: list) -> None:
        self.path = path
        self.key = key
        self.cert = cert
        self.extra = extra
        self.info = cert_info(cert)
        self.info["file"] = os.path.basename(path)
        self.info["file_sha256"] = hashlib.sha256(_read(path)).hexdigest()

    @classmethod
    def load(cls, path: str, password: str) -> "Signer":
        _need()
        if not path or not os.path.isfile(path):
            raise PkiError(tr("certificato non trovato: {x}", x=path or '(nessun file indicato)'))
        try:
            data = _read(path)
        except OSError as e:
            raise PkiError(tr("certificato non leggibile: {e}", e=e)) from None
        try:
            key, cert, extra = pkcs12.load_key_and_certificates(data, password.encode("utf-8") if password else None)
        except ValueError:
            raise PkiError(tr("password errata o file PKCS#12 non valido")) from None
        if key is None or cert is None:
            raise PkiError(tr("il file non contiene sia la chiave privata sia il certificato"))
        if not isinstance(key, (rsa.RSAPrivateKey, ec.EllipticCurvePrivateKey)):
            raise PkiError(tr("tipo di chiave non supportato per la firma CMS (servono RSA o EC)"))
        now = datetime.now(timezone.utc)
        if now < _not_before(cert):
            raise PkiError(tr("il certificato non è ancora valido (dal {x})", x=_utc(_not_before(cert))))
        if now > _not_after(cert):
            raise PkiError(tr("il certificato è scaduto il {x}", x=_utc(_not_after(cert))))
        try:
            ku = cert.extensions.get_extension_for_class(x509.KeyUsage).value
            if not (ku.digital_signature or ku.content_commitment):
                raise PkiError(tr("il certificato non è abilitato alla firma (key usage)"))
        except x509.ExtensionNotFound:
            pass
        return cls(path, key, cert, list(extra or []))

    def sign(self, path: str) -> dict:
        """Firma CMS staccata (DER) del file in <file>.p7s, verificata subito dopo."""
        data = _read(path)
        b = pkcs7.PKCS7SignatureBuilder().set_data(data).add_signer(self.cert, self.key, hashes.SHA256())
        for c in self.extra:
            b = b.add_certificate(c)
        der = b.sign(serialization.Encoding.DER, [pkcs7.PKCS7Options.DetachedSignature, pkcs7.PKCS7Options.Binary])
        out = path + P7S_SUFFIX
        with open(out, "wb") as f:
            f.write(der)
        res = verify_signature(path, out)
        if not res["ok"]:
            raise PkiError(tr("firma scritta ma NON verificabile: ") + res["error"])
        res["file"] = os.path.basename(out)
        return res


def verify_signature(data_path: str, p7s_path: str | None = None) -> dict:
    """Verifica la firma CMS staccata <file>.p7s sul file: {'ok': True/False/None, 'error', 'signer', ...}."""
    p7s_path = p7s_path or data_path + P7S_SUFFIX
    ok, why = available()
    if not ok:
        return {"ok": None, "error": why}
    res: dict = {"ok": False, "error": ""}
    try:
        body = _read(p7s_path)
        data = _read(data_path)
    except OSError as e:
        return {"ok": False, "error": tr("file non leggibile: {e}", e=e)}
    res["p7s_sha256"] = hashlib.sha256(body).hexdigest()
    try:
        ci = _cms.ContentInfo.load(body)
        if ci["content_type"].native != "signed_data":
            raise PkiError(tr("il file non è una firma CMS (SignedData)"))
        sd = ci["content"]
        if sd["encap_content_info"]["content"] is not None and sd["encap_content_info"]["content"].native:
            raise PkiError(tr("la firma non è staccata (contiene già un contenuto)"))
        chk = _signed_data_check(sd, data, "data")
        signer = chk["signer"]
        res["signer"] = cert_info(signer)
        res["chain"] = _chain(signer, chk["pool"])
        res["anchor"] = _anchor(signer, chk["pool"])
        res["signature_algorithm"] = f'{chk["signature_algorithm"]} / {chk["digest_algorithm"]}'
        st = chk["signing_time"]
        if st is not None:
            res["signing_time_utc"] = _utc(st)
            res["signing_time_local"] = _local(st)
            when = st if st.tzinfo else st.replace(tzinfo=timezone.utc)
            res["cert_valid_at_signing"] = _not_before(signer) <= when <= _not_after(signer)
            if not res["cert_valid_at_signing"]:
                raise PkiError(tr("il certificato non era valido all'ora della firma"))
        res["ok"] = True
    except PkiError as e:
        res["error"] = str(e)
    except Exception as e:  # noqa: BLE001
        res["error"] = tr("firma non leggibile: {e}", e=e)
    return res


def describe_check(kind: str, r: dict) -> str:
    """Una riga di esito per la verifica del sigillo e i report."""
    if r.get("ok") is None:
        return tr("{kind}: verifica non eseguita ({error})", kind=kind, error=r.get('error', ''))
    if not r.get("ok"):
        return tr("{kind} NON valida: {error}", kind=kind, error=r.get('error', ''))
    if "gen_time_utc" in r or "tsr_sha256" in r:          # marca temporale (kind arriva già tradotto)
        tsa = (r.get("tsa_certificate") or {}).get("subject_cn") or r.get("tsa_name", "")
        return tr("{kind} valida: {gen_time_utc} · TSA {tsa} · seriale {serial}", kind=kind, gen_time_utc=r.get('gen_time_utc', ''), tsa=tsa, serial=r.get('serial', ''))
    s = r.get("signer") or {}
    return tr("{kind} valida: {subject_cn} (emesso da {issuer_cn}, seriale {serial})", kind=kind, subject_cn=s.get('subject_cn', ''), issuer_cn=s.get('issuer_cn', ''), serial=s.get('serial', ''))


# ====================================================================== radici fidate (verifica offline)
TRUST_DIRNAME = "trust"     # accanto a WebSnex: certificati radice aggiuntivi (.pem .crt .cer), es. quello di FreeTSA
_trust_cache: list | None = None


def trust_dirs() -> list[str]:
    from .paths import BUNDLE_DIR, HOME_DIR
    return list(dict.fromkeys([os.path.join(HOME_DIR, TRUST_DIRNAME), os.path.join(BUNDLE_DIR, TRUST_DIRNAME)]))


def _load_certs(blob: bytes) -> list:
    import warnings
    with warnings.catch_warnings():               # alcuni certificati di Windows hanno seriali non conformi
        warnings.simplefilter("ignore")
        return _load_certs_raw(blob)


def _load_certs_raw(blob: bytes) -> list:
    if b"-----BEGIN" in blob:
        try:
            return list(x509.load_pem_x509_certificates(blob))
        except ValueError:
            return []
    try:
        return [x509.load_der_x509_certificate(blob)]
    except ValueError:
        return []


def trust_store() -> list[tuple]:
    """Certificati letti solo da disco (nessun accesso alla rete): archivio dei certificati di Windows e la
    cartella trust/. [(certificato, origine, è_radice_fidata)]; le CA intermedie servono solo a completare la catena."""
    global _trust_cache
    if _trust_cache is not None:
        return _trust_cache
    out: list[tuple] = []
    if os.name == "nt":
        import ssl
        for store, label, anchor in (("ROOT", tr("radici fidate di Windows"), True),
                                     ("CA", tr("CA intermedie di Windows"), False)):
            try:
                for der, enc, _trust in ssl.enum_certificates(store):  # type: ignore[attr-defined]
                    if enc == "x509_asn":
                        out += [(c, label, anchor) for c in _load_certs(der)]
            except (OSError, AttributeError):
                pass
    for d in trust_dirs():
        try:
            names = sorted(os.listdir(d))
        except OSError:
            continue
        for n in names:
            if n.lower().endswith((".pem", ".crt", ".cer", ".der")):
                try:
                    out += [(c, tr("cartella {d}", d=d), True) for c in _load_certs(_read(os.path.join(d, n)))]
                except OSError:
                    pass
    _trust_cache = out
    return out


def _anchor(signer, pool: list) -> dict:
    """Collega il certificato a una radice fidata (trust_store) verificando ogni firma della catena, con i
    certificati inclusi e quelli del computer. {'trusted': True/False, 'root', 'source'}.
    Niente rete, quindi nessun controllo di revoca (CRL/OCSP)."""
    store = trust_store()
    anchors = {c.fingerprint(hashes.SHA256()): src for c, src, is_anchor in store if is_anchor}
    cands = list(pool) + [c for c, _s, _a in store]
    cur, seen = signer, set()
    while True:
        fp = cur.fingerprint(hashes.SHA256())
        if fp in anchors:
            return {"trusted": True, "root": _name(cur.subject, short=True), "source": anchors[fp]}
        if fp in seen or cur.subject == cur.issuer:
            return {"trusted": False, "root": _name(cur.subject, short=True), "source": ""}
        seen.add(fp)
        nxt = None
        for p in cands:
            if p.subject == cur.issuer and p.fingerprint(hashes.SHA256()) != fp:
                try:
                    cur.verify_directly_issued_by(p)
                    nxt = p
                    break
                except Exception:  # noqa: BLE001
                    continue
        if nxt is None:
            return {"trusted": False, "root": _name(cur.issuer, short=True), "source": ""}
        cur = nxt


def describe_anchor(kind: str, r: dict) -> str:
    """Una riga sulla fiducia nel certificato (radice fidata trovata sul computer, senza rete)."""
    a = r.get("anchor") or {}
    if not r.get("ok") or not a:
        return ""
    if a.get("trusted"):
        return tr("{kind}: certificato collegato alla radice fidata «{root}» ({source})", kind=kind,
                  root=a.get("root", ""), source=a.get("source", ""))
    return tr("{kind}: radice «{root}» non presente tra i certificati fidati di questo computer: crittografia "
              "valida, ma l'identità va confermata con il certificato pubblicato (o aggiungendolo alla cartella "
              "trust)", kind=kind, root=a.get("root", ""))
