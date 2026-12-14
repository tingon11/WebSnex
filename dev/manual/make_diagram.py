#!/usr/bin/env python3
# WebSnex — schema della protezione delle prove.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Disegna lo schema "come WebSnex protegge le prove" (impronte, firma, marche temporali, sigillo, verifica)
in tutte le lingue del manuale: docs/manual/img/<lingua>/31_schema_protezione.png

Serve Pillow e il carattere Segoe UI di Windows.

    python dev\\manual\\make_diagram.py
"""
from __future__ import annotations

import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "docs", "manual", "img")
NAME = "31_schema_protezione.png"
FONTS = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")

# colori dell'interfaccia (websnex/gui/theme.py)
BG, PANEL, BORDER, TEXT, SOFT, DIM = "#07090c", "#0d1117", "#2a3644", "#d5dde6", "#aab6c3", "#6e7b89"
ACCENT, OK, WARN, ERR = "#7b95dd", "#34d399", "#fbbf24", "#f87171"

# per ogni lingua: titolo, poi (titolo, testo) per i passi 1, 2, 2a, 2b, 3, 4, 5, 6, 7, poi le due etichette di fase
T = {
    "it": ("Come WebSnex protegge le prove", [
        ("Sessione di acquisizione", "HAR con i corpi delle risposte, screenshot, sorgenti, video, pcapng, download · impronta SHA-256 di ogni file"),
        ("Manifest della sessione", "manifest.json: l'elenco dei file con le loro impronte, alla chiusura della sessione"),
        ("Firma CMS  (.p7s)", "con il certificato dell'operatore (.p12/.pfx): chi"),
        ("Marca temporale RFC 3161  (.tsr)", "rilasciata da una TSA di terze parti: quando"),
        ("Registro di audit  (audit.jsonl)", "dall'apertura del caso, ogni operazione con ora, operatore e PC; ogni riga contiene l'impronta della precedente (catena di hash)"),
        ("Sigillo del caso  (seal.json)", "verifica, report finali, impronta di ogni file (manifest e report compresi) e del registro; i file diventano di sola lettura"),
        ("Marca temporale RFC 3161 su seal.json  (seal.json.tsr)", "data certa del sigillo, che copre report, registro e impronte"),
        ("Esportazione", ".zip + .sha256 + attestazione PDF con le impronte dello zip e di seal.json"),
        ("Secondo investigatore: «Verifica un caso ricevuto»", "senza rete: zip contro .sha256 e PDF, file contro seal.json, catena del registro, manifest, firme e marche fino alle radici fidate"),
    ], "esito verde (integro) o rosso, con il file alterato", ("ACQUISIZIONE", "CASO E SIGILLO", "CONSEGNA E VERIFICA")),
    "en": ("How WebSnex protects the evidence", [
        ("Acquisition session", "HAR with response bodies, screenshots, page sources, video, pcapng, downloads · SHA-256 hash of every file"),
        ("Session manifest", "manifest.json: the list of files with their hashes, written when the session closes"),
        ("CMS signature  (.p7s)", "with the operator's certificate (.p12/.pfx): who"),
        ("RFC 3161 timestamp  (.tsr)", "issued by a third-party TSA: when"),
        ("Audit log  (audit.jsonl)", "from the opening of the case, every operation with time, operator and PC; each line holds the hash of the previous one (hash chain)"),
        ("Case seal  (seal.json)", "verification, final reports, hash of every file (manifests and reports included) and of the log; files become read-only"),
        ("RFC 3161 timestamp on seal.json  (seal.json.tsr)", "certified date of the seal, covering reports, log and hashes"),
        ("Export", ".zip + .sha256 + PDF attestation with the hashes of the zip and of seal.json"),
        ("Second investigator: «Verify a received case»", "without network: zip against .sha256 and PDF, files against seal.json, log chain, manifests, signatures and timestamps up to trusted roots"),
    ], "green (intact) or red result, naming the altered file", ("ACQUISITION", "CASE AND SEAL", "HANDOVER AND VERIFICATION")),
    "de": ("Wie WebSnex die Beweise schützt", [
        ("Erfassungssitzung", "HAR mit Antwortinhalten, Screenshots, Quelltexte, Video, pcapng, Downloads · SHA-256-Hash jeder Datei"),
        ("Sitzungsmanifest", "manifest.json: die Liste der Dateien mit ihren Hashwerten, beim Schließen der Sitzung erstellt"),
        ("CMS-Signatur  (.p7s)", "mit dem Zertifikat des Bedieners (.p12/.pfx): wer"),
        ("RFC-3161-Zeitstempel  (.tsr)", "ausgestellt von einer unabhängigen TSA: wann"),
        ("Audit-Protokoll  (audit.jsonl)", "ab der Eröffnung des Falls jeder Vorgang mit Zeit, Bediener und PC; jede Zeile enthält den Hash der vorherigen (Hash-Kette)"),
        ("Fallsiegel  (seal.json)", "Prüfung, Abschlussberichte, Hash jeder Datei (Manifeste und Berichte eingeschlossen) und des Protokolls; Dateien werden schreibgeschützt"),
        ("RFC-3161-Zeitstempel auf seal.json  (seal.json.tsr)", "bestätigtes Datum der Versiegelung, deckt Berichte, Protokoll und Hashwerte ab"),
        ("Export", ".zip + .sha256 + PDF-Bescheinigung mit den Hashwerten des Zip und von seal.json"),
        ("Zweiter Ermittler: «Empfangenen Fall prüfen»", "ohne Netzwerk: Zip gegen .sha256 und PDF, Dateien gegen seal.json, Protokollkette, Manifeste, Signaturen und Zeitstempel bis zu vertrauenswürdigen Stammzertifikaten"),
    ], "Ergebnis grün (unversehrt) oder rot, mit der veränderten Datei", ("ERFASSUNG", "FALL UND SIEGEL", "ÜBERGABE UND PRÜFUNG")),
    "fr": ("Comment WebSnex protège les preuves", [
        ("Session d'acquisition", "HAR avec le corps des réponses, captures d'écran, sources, vidéo, pcapng, téléchargements · empreinte SHA-256 de chaque fichier"),
        ("Manifeste de la session", "manifest.json : la liste des fichiers avec leurs empreintes, à la clôture de la session"),
        ("Signature CMS  (.p7s)", "avec le certificat de l'opérateur (.p12/.pfx) : qui"),
        ("Horodatage RFC 3161  (.tsr)", "délivré par une TSA tierce : quand"),
        ("Journal d'audit  (audit.jsonl)", "dès l'ouverture du dossier, chaque opération avec heure, opérateur et PC ; chaque ligne contient l'empreinte de la précédente (chaîne de hachage)"),
        ("Scellé du dossier  (seal.json)", "vérification, rapports finaux, empreinte de chaque fichier (manifestes et rapports compris) et du journal ; les fichiers passent en lecture seule"),
        ("Horodatage RFC 3161 de seal.json  (seal.json.tsr)", "date certaine du scellé, qui couvre rapports, journal et empreintes"),
        ("Exportation", ".zip + .sha256 + attestation PDF avec les empreintes du zip et de seal.json"),
        ("Second enquêteur : « Vérifier un dossier reçu »", "sans réseau : zip contre .sha256 et PDF, fichiers contre seal.json, chaîne du journal, manifestes, signatures et horodatages jusqu'aux racines de confiance"),
    ], "résultat vert (intègre) ou rouge, avec le fichier altéré", ("ACQUISITION", "DOSSIER ET SCELLÉ", "REMISE ET VÉRIFICATION")),
    "es": ("Cómo protege WebSnex las pruebas", [
        ("Sesión de adquisición", "HAR con el cuerpo de las respuestas, capturas, código fuente, vídeo, pcapng, descargas · huella SHA-256 de cada archivo"),
        ("Manifiesto de la sesión", "manifest.json: la lista de archivos con sus huellas, al cerrar la sesión"),
        ("Firma CMS  (.p7s)", "con el certificado del operador (.p12/.pfx): quién"),
        ("Sello de tiempo RFC 3161  (.tsr)", "emitido por una TSA independiente: cuándo"),
        ("Registro de auditoría  (audit.jsonl)", "desde la apertura del caso, cada operación con hora, operador y PC; cada línea contiene la huella de la anterior (cadena de hash)"),
        ("Sello del caso  (seal.json)", "verificación, informes finales, huella de cada archivo (manifiestos e informes incluidos) y del registro; los archivos pasan a solo lectura"),
        ("Sello de tiempo RFC 3161 sobre seal.json  (seal.json.tsr)", "fecha cierta del sellado, que cubre informes, registro y huellas"),
        ("Exportación", ".zip + .sha256 + certificado PDF con las huellas del zip y de seal.json"),
        ("Segundo investigador: «Verificar un caso recibido»", "sin red: zip contra .sha256 y PDF, archivos contra seal.json, cadena del registro, manifiestos, firmas y sellos hasta las raíces de confianza"),
    ], "resultado verde (íntegro) o rojo, con el archivo alterado", ("ADQUISICIÓN", "CASO Y SELLADO", "ENTREGA Y VERIFICACIÓN")),
    "nl": ("Hoe WebSnex het bewijs beschermt", [
        ("Acquisitiesessie", "HAR met de inhoud van de antwoorden, schermafbeeldingen, broncode, video, pcapng, downloads · SHA-256-hash van elk bestand"),
        ("Sessiemanifest", "manifest.json: de lijst van bestanden met hun hashes, bij het sluiten van de sessie"),
        ("CMS-handtekening  (.p7s)", "met het certificaat van de operator (.p12/.pfx): wie"),
        ("RFC 3161-tijdstempel  (.tsr)", "uitgegeven door een onafhankelijke TSA: wanneer"),
        ("Auditlogboek  (audit.jsonl)", "vanaf het openen van de zaak elke handeling met tijd, operator en pc; elke regel bevat de hash van de vorige (hashketen)"),
        ("Zaakzegel  (seal.json)", "controle, eindrapporten, hash van elk bestand (manifesten en rapporten inbegrepen) en van het logboek; bestanden worden alleen-lezen"),
        ("RFC 3161-tijdstempel op seal.json  (seal.json.tsr)", "gecertificeerde datum van de verzegeling, die rapporten, logboek en hashes dekt"),
        ("Export", ".zip + .sha256 + pdf-verklaring met de hashes van de zip en van seal.json"),
        ("Tweede onderzoeker: «Ontvangen zaak controleren»", "zonder netwerk: zip tegen .sha256 en pdf, bestanden tegen seal.json, logboekketen, manifesten, handtekeningen en tijdstempels tot vertrouwde basiscertificaten"),
    ], "resultaat groen (intact) of rood, met het gewijzigde bestand", ("ACQUISITIE", "ZAAK EN ZEGEL", "OVERDRACHT EN CONTROLE")),
    "pl": ("Jak WebSnex chroni dowody", [
        ("Sesja pozyskania", "HAR z treścią odpowiedzi, zrzuty ekranu, źródła, wideo, pcapng, pobrane pliki · skrót SHA-256 każdego pliku"),
        ("Manifest sesji", "manifest.json: lista plików z ich skrótami, tworzona przy zamknięciu sesji"),
        ("Podpis CMS  (.p7s)", "certyfikatem operatora (.p12/.pfx): kto"),
        ("Znacznik czasu RFC 3161  (.tsr)", "wydany przez niezależną TSA: kiedy"),
        ("Dziennik audytu  (audit.jsonl)", "od otwarcia sprawy każda operacja z czasem, operatorem i komputerem; każdy wiersz zawiera skrót poprzedniego (łańcuch skrótów)"),
        ("Pieczęć sprawy  (seal.json)", "weryfikacja, raporty końcowe, skrót każdego pliku (z manifestami i raportami) oraz dziennika; pliki stają się tylko do odczytu"),
        ("Znacznik czasu RFC 3161 dla seal.json  (seal.json.tsr)", "pewna data zapieczętowania, obejmująca raporty, dziennik i skróty"),
        ("Eksport", ".zip + .sha256 + poświadczenie PDF ze skrótami pliku zip i seal.json"),
        ("Drugi śledczy: «Zweryfikuj otrzymaną sprawę»", "bez sieci: zip względem .sha256 i PDF, pliki względem seal.json, łańcuch dziennika, manifesty, podpisy i znaczniki czasu aż do zaufanych certyfikatów głównych"),
    ], "wynik zielony (nienaruszony) lub czerwony, ze wskazaniem zmienionego pliku", ("POZYSKANIE", "SPRAWA I PIECZĘĆ", "PRZEKAZANIE I WERYFIKACJA")),
    "el": ("Πώς το WebSnex προστατεύει τα αποδεικτικά", [
        ("Συνεδρία λήψης", "HAR με το περιεχόμενο των αποκρίσεων, στιγμιότυπα, πηγαίος κώδικας, βίντεο, pcapng, λήψεις · αποτύπωμα SHA-256 κάθε αρχείου"),
        ("Manifest της συνεδρίας", "manifest.json: η λίστα των αρχείων με τα αποτυπώματά τους, στο κλείσιμο της συνεδρίας"),
        ("Υπογραφή CMS  (.p7s)", "με το πιστοποιητικό του χειριστή (.p12/.pfx): ποιος"),
        ("Χρονοσήμανση RFC 3161  (.tsr)", "από ανεξάρτητη TSA: πότε"),
        ("Αρχείο ελέγχου  (audit.jsonl)", "από το άνοιγμα της υπόθεσης, κάθε ενέργεια με ώρα, χειριστή και υπολογιστή· κάθε γραμμή περιέχει το αποτύπωμα της προηγούμενης (αλυσίδα κατακερματισμού)"),
        ("Σφραγίδα της υπόθεσης  (seal.json)", "έλεγχος, τελικές αναφορές, αποτύπωμα κάθε αρχείου (μαζί με manifest και αναφορές) και του αρχείου ελέγχου· τα αρχεία γίνονται μόνο για ανάγνωση"),
        ("Χρονοσήμανση RFC 3161 στο seal.json  (seal.json.tsr)", "βέβαιη ημερομηνία σφράγισης, που καλύπτει αναφορές, αρχείο ελέγχου και αποτυπώματα"),
        ("Εξαγωγή", ".zip + .sha256 + βεβαίωση PDF με τα αποτυπώματα του zip και του seal.json"),
        ("Δεύτερος ερευνητής: «Επαλήθευση παραληφθείσας υπόθεσης»", "χωρίς δίκτυο: zip με .sha256 και PDF, αρχεία με seal.json, αλυσίδα του αρχείου ελέγχου, manifest, υπογραφές και χρονοσημάνσεις έως τις αξιόπιστες ρίζες"),
    ], "αποτέλεσμα πράσινο (ακέραιο) ή κόκκινο, με το αλλοιωμένο αρχείο", ("ΛΗΨΗ", "ΥΠΟΘΕΣΗ ΚΑΙ ΣΦΡΑΓΙΔΑ", "ΠΑΡΑΔΟΣΗ ΚΑΙ ΕΠΑΛΗΘΕΥΣΗ")),
    "sq": ("Si i mbron WebSnex provat", [
        ("Seanca e marrjes", "HAR me përmbajtjen e përgjigjeve, pamje ekrani, kodi burimor, video, pcapng, shkarkime · gjurmë SHA-256 e çdo skedari"),
        ("Manifesti i seancës", "manifest.json: lista e skedarëve me gjurmët e tyre, në mbylljen e seancës"),
        ("Nënshkrim CMS  (.p7s)", "me certifikatën e operatorit (.p12/.pfx): kush"),
        ("Vulë kohore RFC 3161  (.tsr)", "e lëshuar nga një TSA e pavarur: kur"),
        ("Regjistri i auditimit  (audit.jsonl)", "që nga hapja e çështjes, çdo veprim me orën, operatorin dhe kompjuterin; çdo rresht përmban gjurmën e të mëparshmit (zinxhir hash-esh)"),
        ("Vula e çështjes  (seal.json)", "verifikim, raporte përfundimtare, gjurma e çdo skedari (përfshirë manifestet dhe raportet) dhe e regjistrit; skedarët bëhen vetëm për lexim"),
        ("Vulë kohore RFC 3161 mbi seal.json  (seal.json.tsr)", "data e sigurt e vulosjes, që mbulon raportet, regjistrin dhe gjurmët"),
        ("Eksportimi", ".zip + .sha256 + vërtetim PDF me gjurmët e zip-it dhe të seal.json"),
        ("Hetuesi i dytë: «Verifiko një çështje të marrë»", "pa rrjet: zip kundrejt .sha256 dhe PDF, skedarët kundrejt seal.json, zinxhiri i regjistrit, manifestet, nënshkrimet dhe vulat kohore deri te rrënjët e besuara"),
    ], "rezultat jeshil (i paprekur) ose i kuq, me skedarin e ndryshuar", ("MARRJA", "ÇËSHTJA DHE VULA", "DORËZIMI DHE VERIFIKIMI")),
}

S = 2                      # disegno a doppia risoluzione, poi riduco: bordi e testi più puliti
W = 1000
PAD = 28
GAP = 26


def font(name: str, size: int):
    return ImageFont.truetype(os.path.join(FONTS, name), size * S)


F_TITLE = font("seguisb.ttf", 24)
F_BOX = font("seguisb.ttf", 15)
F_TEXT = font("segoeui.ttf", 13)
F_PHASE = font("seguisb.ttf", 11)
F_NUM = font("seguisb.ttf", 13)
F_NUM2 = font("seguisb.ttf", 11)


def wrap(text: str, f, width: int) -> list[str]:
    lines, cur = [], ""
    for word in text.split(" "):
        test = (cur + " " + word).strip()
        if f.getlength(test) <= width or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def box_height(title: str, text: str, width: int, extra: str = "") -> int:
    inner = width - 2 * 18 * S - 34 * S
    h = 14 * S + len(wrap(title, F_BOX, inner)) * 21 * S + 4 * S + len(wrap(text, F_TEXT, inner)) * 19 * S + 14 * S
    if extra:
        h += len(wrap(extra, F_TEXT, inner)) * 19 * S + 6 * S
    return h


def draw_box(d: ImageDraw.ImageDraw, x: int, y: int, w: int, num: str, title: str, text: str, color: str,
             extra: str = "") -> int:
    h = box_height(title, text, w, extra)
    d.rounded_rectangle((x, y, x + w, y + h), radius=8 * S, fill=PANEL, outline=BORDER, width=1 * S)
    d.rounded_rectangle((x, y, x + 5 * S, y + h), radius=3 * S, fill=color)
    cx, cy = x + 18 * S + 12 * S, y + 14 * S + 11 * S
    r = 12 * S if len(num) == 1 else 14 * S
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=color, width=2 * S)
    d.text((cx, cy), num, font=F_NUM if len(num) == 1 else F_NUM2, fill=color, anchor="mm")
    tx = x + 18 * S + 34 * S
    inner = w - 2 * 18 * S - 34 * S
    ty = y + 14 * S
    for line in wrap(title, F_BOX, inner):
        d.text((tx, ty), line, font=F_BOX, fill=TEXT)
        ty += 21 * S
    ty += 4 * S
    for line in wrap(text, F_TEXT, inner):
        d.text((tx, ty), line, font=F_TEXT, fill=SOFT)
        ty += 19 * S
    if extra:
        ty += 6 * S
        for line in wrap(extra, F_TEXT, inner):
            d.text((tx, ty), line, font=F_TEXT, fill=OK)
            ty += 19 * S
    return y + h


def arrow(d: ImageDraw.ImageDraw, x: int, y0: int, y1: int, color: str = DIM) -> None:
    d.line((x, y0 + 3 * S, x, y1 - 9 * S), fill=color, width=2 * S)
    d.polygon([(x - 6 * S, y1 - 10 * S), (x + 6 * S, y1 - 10 * S), (x, y1 - 2 * S)], fill=color)


def phase(d: ImageDraw.ImageDraw, y: int, label: str) -> int:
    d.text((PAD * S, y), label, font=F_PHASE, fill=DIM)
    lw = int(F_PHASE.getlength(label))
    d.line((PAD * S + lw + 10 * S, y + 9 * S, (W - PAD) * S, y + 9 * S), fill=BORDER, width=1 * S)
    return y + 26 * S


def render(lang: str) -> Image.Image:
    title, steps, result, phases = T[lang]
    img = Image.new("RGB", (W * S, 3000 * S), BG)
    d = ImageDraw.Draw(img)
    x0, full = PAD * S, (W - 2 * PAD) * S
    mid = x0 + full // 2
    y = PAD * S
    d.text((x0, y), title, font=F_TITLE, fill=TEXT)
    y += 50 * S
    y = phase(d, y, phases[0])
    y = draw_box(d, x0, y, full, "1", *steps[0], ACCENT)
    arrow(d, mid, y, y + GAP * S)
    y += GAP * S
    y = draw_box(d, x0, y, full, "2", *steps[1], ACCENT)
    # firma e marca affiancate
    half = (full - 20 * S) // 2
    top = y + GAP * S
    arrow(d, x0 + half // 2, y, top)
    arrow(d, x0 + half + 20 * S + half // 2, y, top)
    h = max(box_height(*steps[2], half), box_height(*steps[3], half))
    for i, (bx, col) in enumerate(((x0, ACCENT), (x0 + half + 20 * S, WARN))):
        t, txt = steps[2 + i]
        draw_box(d, bx, top, half, "2" + "ab"[i], t, txt, col)
    y = top + h + 22 * S
    y = phase(d, y, phases[1])
    y = draw_box(d, x0, y, full, "3", *steps[4], ACCENT)
    arrow(d, mid, y, y + GAP * S)
    y += GAP * S
    y = draw_box(d, x0, y, full, "4", *steps[5], ACCENT)
    arrow(d, mid, y, y + GAP * S)
    y += GAP * S
    y = draw_box(d, x0, y, full, "5", *steps[6], WARN)
    y += 22 * S
    y = phase(d, y, phases[2])
    y = draw_box(d, x0, y, full, "6", *steps[7], ACCENT)
    arrow(d, mid, y, y + GAP * S)
    y += GAP * S
    y = draw_box(d, x0, y, full, "7", *steps[8], OK, extra="→  " + result)
    img = img.crop((0, 0, W * S, y + PAD * S))
    return img.resize((W, img.height // S), Image.LANCZOS)


def main() -> None:
    langs = sys.argv[1:] or list(T)
    for lang in langs:
        folder = os.path.join(OUT, lang)
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, NAME)
        render(lang).save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main()
