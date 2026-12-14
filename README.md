# WebSnex

**English** · [Italiano](README.it.md)

Forensic acquisition of web pages with an isolated Gecko browser (Firefox ESR), for Windows.
Python + CustomTkinter, dark theme, frameless window.

## Download

Download `WebSnex-<version>-win-x64.zip` from the [Releases](https://github.com/tingon11/WebSnex/releases)
page, check it against its `.sha256` file and extract it anywhere, even on a USB stick. It contains a single
`WebSnex.exe`: no installation needed. Settings, downloaded components, temporary files and cases are created
next to the executable.

## Run from source

    python -m venv .venv
    .venv\Scripts\pip install -r requirements.txt
    .venv\Scripts\python gui.py

Build the executable and the zip (needs PyInstaller):

    .venv\Scripts\pip install pyinstaller
    .venv\Scripts\python dev\build.py

## Languages

Interface, PDF reports and manual in English, Italian, German, French, Spanish, Dutch, Polish, Greek and
Albanian. On first start WebSnex asks for the language and shows the disclaimer, which must be read to the end
and accepted before using the program; the language can then be changed in the General tab. Interface texts are
in `websnex/i18n_strings.py` (the key is the Italian text), the disclaimer in `websnex/terms.py`.

## How it works

1. **Settings** (main window): case and operator, destination folder, network path (direct, HTTP/SOCKS5 proxy,
   Tor), evidence types, hashes, time and signature, browser, components.
2. **Start new session in the browser** (Current case page): Firefox starts with an isolated profile in its own
   window, driven over WebDriver BiDi (built into Firefox, no geckodriver). Next to it opens the session window:
   visible-area and full-page screenshots, page source, notes, capture of the video in the page.
3. **Close and seal the session**: HTTP log closed, manifest with the hash of every file, RFC 3161 timestamp
   and optional signature, seal recorded in the audit log.
4. **Cases page**: list of open and sealed cases. From here you create a new case, continue an open case to add
   sessions, browse a case read-only (sessions, screenshots, sources, videos, audit log, reports) and close it.
5. **Close and seal the case**: check of the audit chain and of every session manifest, final PDF reports in
   `reports/` (one for the case with all sessions and one per session), `seal.json` with the hash of every file
   of the case, a "case sealed" entry in the audit log with the hash of `seal.json`, files set read-only. A sealed
   case accepts no more sessions or log entries; "Verify the seal" redoes every check.
6. **Delete / archive / export** (Cases page): an open case can be deleted (after confirmation); a sealed case
   is archived: seal verified, zip re-read file by file against `seal.json`, SHA-256 of the zip and an
   `archivio.json` card in `cases/_archivio/<case>/`, then the case leaves the list. With the "Archive" filter an
   archived case can be browsed read-only (extracted into `work/consultazione-archivio`) and exported (zip +
   .sha256 + PDF attestation). Deletions, archivings and exports are recorded, hash-chained, in
   `cases/_registro-casi.jsonl`.
7. **Delete a session** (from the read-only view, open cases only): the session folder is deleted, but the lines
   already written in `audit.jsonl` stay; a `sessione_eliminata` event is appended with operator, time, reason,
   manifest hash and the list of deleted files with their SHA-256. The hash chain stays intact; verification,
   seal, reports and the read-only view show the session as "deleted".
8. **Log check**: on the Cases page, "Check the case logs" recomputes the audit chain, the manifest of every
   session (with timestamp and signature) and, if present, the seal; the result is shown on a green (all intact)
   or red (problems) bar, with the details one click away. In the read-only view, "Check the log" recomputes the
   hash chain only.
9. **Left menu**: Cases, Current case and Settings (the tabs) are pages; "Manual" opens the manual viewer
   (`docs/manual/<language>/MANUAL.md`, in 9 languages with annotated screenshots, table of contents and
   search).

In the **General** tab you set the logo and the three header lines of the operator's organisation: they appear
on the cover of the reports and, small, in the header of every page (with the page number).

## Folders (portable program: everything stays here)

    config.json              settings (never in the repository)
    tools/firefox/           Firefox ESR downloaded from the Components tab (checked against Mozilla's SHA-512)
    tools/wireshark/         Wireshark extracted from the official package (optional: to read the captures)
    tools/tor/               Tor Expert Bundle (optional: for the Tor exit, checked against the Tor Project's SHA-256)
    work/                    temporary files: disposable profiles, downloads
    cases/<case>/            a case
        audit.jsonl          audit log: every operation, hash-chained (resumed at every session)
        case.json            case, operator and environment data
        <YYYYMMDD-HHMMSS>/   a session: screenshots/, html/, downloads/, network/, video/, manifest.json(.sha256,
                             .tsr timestamp, .p7s signature)
        reports/             PDF and HTML reports of the case: interim ("Case PDF report") and final (seal)
        seal.json(.sha256)   case seal: hash of every file, last hash of the audit log
    branding/                organisation logo for the reports
    work/consultazione/      copies of files opened from the read-only view with another program

## Code

    websnex/acquisition.py   the acquisition session
    websnex/bidi.py          WebDriver BiDi client
    websnex/custody.py       hash-chained audit log, file hashes, verification
    websnex/cases.py         case list, new case, session contents, case seal and its verification
    websnex/firefox.py       Firefox lookup, isolated profile, start
    websnex/netcheck.py      DNS, whois, traceroute of the site
    websnex/report.py        case reports; the PDF is printed by the portable Firefox without a window
    websnex/relay.py         local relay: the browser goes out only through here, from reserved ports (DNS included)
    websnex/capture.py       packet copy of the browser only: Windows pktmon on the exit adapter, filtered on the
                             relay connections (requires administrator confirmation)
    websnex/tools.py         third-party components in tools/
    websnex/tor.py           Tor Expert Bundle: download, check, start and stop
    websnex/pki.py           RFC 3161 timestamp and CMS signature of the manifest, with their verification
    websnex/har.py           HAR 1.2 archive of the session, built from the HTTP log and the response bodies
    websnex/screenrec.py     session video: browser window, Motion-JPEG in an AVI written in Python
    websnex/gui/             interface (app.py main window, session.py session window,
                             cases.py case manager and read-only view, manual.py manual viewer)
    dev/make_logo.py         regenerates logo and icon (Panchang font)
    dev/manual/              manual texts, screenshots and annotations
    dev/build.py             single-file Windows x64 executable and zip with SHA-256

## Timestamp and manifest signature ("Time and signature" tab)

When each session closes, after `manifest.json`:

- **RFC 3161 timestamp**: the SHA-256 of the manifest goes to the chosen TSA (default `https://freetsa.org/tsr`,
  with Sectigo and DigiCert as fallbacks); the response is saved as `manifest.json.tsr`, verified at once (hash,
  nonce, TSA signature, "timeStamping" usage of the certificate) and recorded in the audit log
  (`marca_temporale`). The request leaves from the PC, not through the browser's proxy, and contains only the hash.
- **Detached CMS/PKCS#7 signature**: `manifest.json.p7s`, with the operator's `.p12`/`.pfx` certificate. The
  password is asked when the session opens (the certificate is checked at once) and is never saved; the key stays
  in memory only until signing. The signature is verified and recorded in the log (`firma_manifest`).

Both appear in the reports (summary, session section with verification at the report date) and are checked again
when the case is sealed and by "Verify the seal". They can also be verified without WebSnex:

    openssl ts -verify -data manifest.json -in manifest.json.tsr -CAfile tsa-root.pem
    openssl cms -verify -binary -inform DER -in manifest.json.p7s -content manifest.json -CAfile root.pem -purpose any

Libraries: `cryptography` (Apache-2.0 / BSD-3-Clause) and `asn1crypto` (MIT).

## HAR archive and session video ("Evidence" tab)

- **HAR 1.2 archive** (`network/session.har`): built at closing from `network/http-log.jsonl` (WebDriver BiDi
  events: requests, responses, headers, cookies, timings) and from `network/http-bodies.jsonl`, the response bodies
  Firefox keeps during the session (`network.addDataCollector`, up to 10 MB each, audio and video excluded). The two
  sources and the HAR each have their hash in the log (`registro_contenuti`, `har`) and go into the manifest. The
  HAR opens in the developer tools of Firefox or Chrome.
- **Session video** (`video/filmato-sessione-01.avi`, ...): the forensic browser window recorded for the whole
  session at the chosen frame rate (1-30). Windows renders only that window (PrintWindow), even when covered; if the
  graphics card returns black frames WebSnex switches to a screen copy and the log records it. Motion-JPEG encoding
  with Pillow in an AVI written by WebSnex: no ffmpeg, no GPL or patented encoders. Frames identical to the previous
  one take no space. A strip under the picture shows case, session, time and window title;
  `video/filmato-sessione-fotogrammi.csv` gives the UTC time of every new frame. Every file has its hash
  (`filmato_sessione`, `filmato_fotogrammi`); the report shows six sample frames. It plays in VLC, MPC-HC or
  Windows Media Player.

## Network path ("Network path" tab)

The forensic browser goes out directly, through an HTTP or SOCKS5 proxy, or through Tor (the Tor service already
running on the PC, or the Tor Expert Bundle from the Components tab, started on a private port and checked with
check.torproject.org). DNS: system, Google, Cloudflare, Quad9 or custom servers (DNS-over-HTTPS for the browser).
Before browsing WebSnex records the public exit IP, DNS, whois and traceroute of the start site; onion services
skip DNS, whois and traceroute. The optional packet copy (pcapng, Windows pktmon, no Npcap) contains only the
forensic browser's traffic and needs administrator rights.

## What WebSnex does on the target page (tool footprint)

Every session writes `tool-actions.jsonl`: each WebDriver BiDi command sent to the forensic browser, with the time
to the millisecond, the tab, the WebSnex action that issued it and, for scripts run in the page, the SHA-256 hash and
full source. The file is hashed into the session manifest (signed and timestamped) and summarised in the session
report ("Tool footprint").

- **Read-only** (no change to the page): address and title, foreground tab (`document.visibilityState`,
  `document.hasFocus()`), page source (`outerHTML`). Screenshots of the visible area are rendered by the browser,
  with no script in the page.
- **Temporary changes, then restored**: the full-page screenshot scrolls the page one screen at a time, makes
  `sticky` elements static and hides `fixed` ones after the first screen (inline styles), then restores styles and
  scroll position; the counts go into the audit log. Video capture draws selection boxes (then removes them),
  reloads the page, rewinds, unmutes and plays the video, and records it in a separate JavaScript sandbox.
- **Navigation**: only the start address and addresses the operator types. WebSnex never clicks, fills forms or
  accepts banners.
- **Detectable**: Firefox driven by WebDriver reports `navigator.webdriver = true` (W3C standard); the profile is
  new, with the configured languages and window size. WebSnex does not hide this.
- **HAR**: every entry has `_websnex.origin` (`page`, `websnex` for the public-IP service tab, `browser` for
  Firefox requests without a tab), plus `initiated_by` for navigations requested through WebSnex and
  `during_tool_action` for requests started while a WebSnex action was changing the page (e.g. lazy images loaded by
  the full-page scroll).
- **Outside the browser** (not in the HAR, recorded in the log): NTP, DNS/whois/traceroute of the start site, Tor
  exit check, RFC 3161 timestamp requests (hash only), download of an original video file.

Details in section 6 of the manual.

## License

Copyright (C) 2026 Andrea Cumini - [www.osintinfo.net](https://www.osintinfo.net)

WebSnex is free software released under the [GNU General Public License version 3](LICENSE), with
additional attribution terms under section 7 described in [NOTICE](NOTICE): every copy and every modified
version must keep the author attribution, both in the files and in the interface, and modified versions must
say they are based on WebSnex and link to this repository. Third-party components and trademarks are listed in
[NOTICE](NOTICE).
