# WebSnex — disclaimer ed esclusione di responsabilità.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Disclaimer di WebSnex in 9 lingue.

Viene mostrato all'apertura (gui/welcome.py) finché non è accettato; l'accettazione viene salvata in
config.json con la versione del testo (TERMS_VERSION) e la data: se la versione cambia, viene richiesto
di nuovo. Lo stesso testo si rilegge dalla scheda Generale.

    text(lang)    -> testo completo nella lingua (it se manca)
    labels(lang)  -> (titolo, Accetto, Rifiuto, Scegli la lingua, nota)
"""
from __future__ import annotations

TERMS_VERSION = "1.0"            # da aumentare quando il testo cambia in modo sostanziale
TERMS_DATE = "2026-12-13"

_IT = """\
DISCLAIMER ED ESCLUSIONE DI RESPONSABILITÀ — WebSnex
Versione {v} del {d}

Leggi con attenzione. Premendo "Accetto" dichiari di aver letto, compreso e accettato integralmente queste condizioni. Se non le accetti, premi "Rifiuto": il programma si chiude e non puoi usarlo.

1. CHE COS'È WEBSNEX
WebSnex è un programma per l'acquisizione di pagine e contenuti web. Apre un browser Firefox con un profilo isolato, annota ogni operazione in un registro di audit a catena di hash, salva istantanee, sorgenti delle pagine, registri di rete, file scaricati, video e, se richiesto, la copia dei pacchetti del browser; calcola le impronte dei file, può applicare una marca temporale e una firma digitale e produce report PDF. È uno strumento di supporto: non sostituisce la competenza, il metodo e il giudizio di chi lo usa.

2. USO CONSENTITO E RESPONSABILITÀ DELL'UTENTE
Il programma va usato soltanto per finalità lecite: attività disposte o autorizzate dall'autorità giudiziaria, incarichi professionali, tutela di diritti propri o di chi ti ha dato un mandato documentato, ricerca e formazione. Sei l'unico responsabile di: (a) verificare che l'acquisizione sia lecita nel tuo paese e in quello in cui si trovano i siti e le persone interessate; (b) rispettare le norme sulla protezione dei dati personali (per esempio il Regolamento UE 2016/679), sul segreto delle comunicazioni, sul diritto d'autore e sull'accesso ai sistemi informatici; (c) non accedere ad aree riservate senza titolo, non aggirare misure di protezione e non usare credenziali altrui; (d) rispettare le condizioni d'uso dei siti, nei limiti in cui sono vincolanti; (e) custodire in modo sicuro i casi, le prove, i certificati e le chiavi di sessione. È vietato usare il programma per sorvegliare, molestare o profilare persone in violazione della legge.

3. VALORE PROBATORIO
WebSnex aiuta a documentare un'acquisizione in modo verificabile, ma non garantisce che le prove raccolte siano ammesse o ritenute attendibili da un giudice, da un'autorità o da una controparte. Il valore di un'acquisizione dipende dal metodo seguito, dalle circostanze, dalla catena di custodia e dalla valutazione di chi la esamina. Il contenuto di una pagina web può dipendere dal momento, dalla posizione, dal dispositivo, dalla lingua, dai cookie, dal proxy e da molti altri fattori; un sito può mostrare contenuti diversi a utenti diversi. L'ora del PC, le marche temporali, i servizi esterni e le copie dei pacchetti hanno limiti tecnici. Controlla sempre i risultati, conserva gli originali e descrivi nel tuo elaborato il metodo usato.

4. NESSUNA GARANZIA ("AS IS")
NEI LIMITI MASSIMI CONSENTITI DALLA LEGGE APPLICABILE, IL PROGRAMMA È FORNITO "COSÌ COM'È" E "COME DISPONIBILE", SENZA GARANZIA DI ALCUN TIPO, ESPRESSA O IMPLICITA, INCLUSE LE GARANZIE DI COMMERCIABILITÀ, IDONEITÀ A UNO SCOPO PARTICOLARE, NON VIOLAZIONE DI DIRITTI ALTRUI, ACCURATEZZA, COMPLETEZZA E CONTINUITÀ DI FUNZIONAMENTO. NON SI GARANTISCE CHE IL PROGRAMMA ACQUISISCA CORRETTAMENTE OGNI SITO, CHE SIA PRIVO DI ERRORI O CHE FUNZIONI CON OGNI VERSIONE DI WINDOWS, DI FIREFOX O DEI SERVIZI ESTERNI.

5. ESCLUSIONE DI RESPONSABILITÀ
IN NESSUN CASO, SALVO QUANTO IMPOSTO INDEROGABILMENTE DALLA LEGGE, L'AUTORE, I COLLABORATORI O I DISTRIBUTORI DEL PROGRAMMA POTRANNO ESSERE RITENUTI RESPONSABILI VERSO DI TE O VERSO TERZI PER QUALSIASI DANNO DIRETTO, INDIRETTO, INCIDENTALE, SPECIALE O CONSEQUENZIALE, INCLUSI LA PERDITA O L'ALTERAZIONE DI DATI E DI PROVE, L'INUTILIZZABILITÀ DI UN'ACQUISIZIONE, L'ESITO DI UN PROCEDIMENTO, SANZIONI, MANCATI GUADAGNI O DANNI DI IMMAGINE, DERIVANTI DALL'USO O DALL'IMPOSSIBILITÀ DI USARE IL PROGRAMMA, ANCHE SE AVVISATI DELLA POSSIBILITÀ DI TALI DANNI. TI IMPEGNI A TENERE INDENNE L'AUTORE DA OGNI PRETESA DI TERZI DERIVANTE DA UN USO DEL PROGRAMMA CONTRARIO A QUESTE CONDIZIONI O ALLA LEGGE.

6. DATI, PRIVACY E SERVIZI DI TERZE PARTI
Il programma funziona sul tuo PC e non invia dati all'autore. I casi, le prove e i report restano nelle cartelle che scegli. Durante l'uso il programma si collega ai siti che visiti e, se attivati, ai servizi esterni: server NTP per il confronto dell'ora, servizio di rilevamento dell'IP pubblico, whois e DNS, servizi di marca temporale (TSA), proxy o rete Tor, siti di Mozilla e di Wireshark per scaricare i componenti. Questi servizi ricevono il tuo indirizzo IP e i dati necessari a rispondere e sono regolati dalle loro condizioni e informative. Il trattamento dei dati personali contenuti nelle acquisizioni è sotto la tua esclusiva responsabilità, come titolare o responsabile del trattamento.

7. COMPONENTI DI TERZE PARTI
Firefox, Wireshark, pktmon e le librerie usate dal programma appartengono ai rispettivi titolari e sono distribuiti con le proprie licenze, che sei tenuto a rispettare. I marchi citati appartengono ai rispettivi proprietari; il loro uso non implica alcuna affiliazione o approvazione.

8. MODIFICHE, LEGGE APPLICABILE E CLAUSOLE FINALI
Queste condizioni possono essere aggiornate nelle versioni successive del programma; all'apertura di una versione con un testo nuovo ti verranno riproposte. Se una clausola fosse invalida, le altre restano efficaci. Salvo norme inderogabili a tua tutela, si applica la legge italiana.

Premendo "Accetto" confermi di avere letto e accettato tutti i punti precedenti, di usare WebSnex solo per finalità lecite e di assumerti ogni responsabilità per l'uso che ne fai.
"""

_EN = """\
DISCLAIMER AND EXCLUSION OF LIABILITY — WebSnex
Version {v} of {d}

Please read carefully. By pressing "I accept" you declare that you have read, understood and fully accepted these conditions. If you do not accept them, press "I decline": the program closes and you may not use it.

1. WHAT WEBSNEX IS
WebSnex is a program for acquiring web pages and web content. It opens a Firefox browser with an isolated profile, records every operation in a hash-chained audit log, saves screenshots, page sources, network logs, downloaded files, videos and, if requested, a copy of the browser's packets; it computes file hashes, can apply a timestamp and a digital signature and produces PDF reports. It is a support tool: it does not replace the expertise, method and judgement of the person using it.

2. PERMITTED USE AND USER RESPONSIBILITY
The program may be used only for lawful purposes: activities ordered or authorised by a judicial authority, professional assignments, protection of your own rights or of those who gave you a documented mandate, research and training. You alone are responsible for: (a) verifying that the acquisition is lawful in your country and in the countries where the websites and the persons concerned are located; (b) complying with the rules on personal data protection (for example EU Regulation 2016/679), confidentiality of communications, copyright and access to computer systems; (c) not accessing restricted areas without entitlement, not circumventing protection measures and not using other people's credentials; (d) respecting the websites' terms of use, to the extent they are binding; (e) keeping cases, evidence, certificates and session keys secure. Using the program to monitor, harass or profile people in breach of the law is forbidden.

3. EVIDENTIAL VALUE
WebSnex helps document an acquisition in a verifiable way, but it does not guarantee that the evidence collected will be admitted or considered reliable by a court, an authority or an opposing party. The value of an acquisition depends on the method followed, the circumstances, the chain of custody and the assessment of whoever examines it. The content of a web page may depend on the time, location, device, language, cookies, proxy and many other factors; a website may show different content to different users. The PC clock, timestamps, external services and packet copies have technical limits. Always check the results, keep the originals and describe the method used in your report.

4. NO WARRANTY ("AS IS")
TO THE MAXIMUM EXTENT PERMITTED BY APPLICABLE LAW, THE PROGRAM IS PROVIDED "AS IS" AND "AS AVAILABLE", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE, NON-INFRINGEMENT, ACCURACY, COMPLETENESS AND UNINTERRUPTED OPERATION. THERE IS NO GUARANTEE THAT THE PROGRAM WILL CORRECTLY ACQUIRE EVERY WEBSITE, THAT IT IS FREE OF ERRORS OR THAT IT WORKS WITH EVERY VERSION OF WINDOWS, FIREFOX OR THE EXTERNAL SERVICES.

5. EXCLUSION OF LIABILITY
IN NO EVENT, EXCEPT AS MANDATORILY REQUIRED BY LAW, SHALL THE AUTHOR, CONTRIBUTORS OR DISTRIBUTORS OF THE PROGRAM BE LIABLE TO YOU OR TO THIRD PARTIES FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL OR CONSEQUENTIAL DAMAGES, INCLUDING LOSS OR ALTERATION OF DATA AND EVIDENCE, UNUSABILITY OF AN ACQUISITION, THE OUTCOME OF PROCEEDINGS, PENALTIES, LOST PROFITS OR REPUTATIONAL DAMAGE, ARISING FROM THE USE OF OR INABILITY TO USE THE PROGRAM, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGES. YOU AGREE TO INDEMNIFY THE AUTHOR AGAINST ANY THIRD-PARTY CLAIM ARISING FROM A USE OF THE PROGRAM CONTRARY TO THESE CONDITIONS OR TO THE LAW.

6. DATA, PRIVACY AND THIRD-PARTY SERVICES
The program runs on your PC and sends no data to the author. Cases, evidence and reports stay in the folders you choose. While in use, the program connects to the websites you visit and, if enabled, to external services: NTP servers for the clock check, a public-IP detection service, whois and DNS, timestamping services (TSA), proxies or the Tor network, the Mozilla and Wireshark websites to download components. These services receive your IP address and the data needed to respond and are governed by their own terms and privacy notices. The processing of personal data contained in the acquisitions is your sole responsibility, as data controller or processor.

7. THIRD-PARTY COMPONENTS
Firefox, Wireshark, pktmon and the libraries used by the program belong to their respective owners and are distributed under their own licences, which you are required to respect. The trademarks mentioned belong to their respective owners; their use does not imply any affiliation or endorsement.

8. CHANGES, APPLICABLE LAW AND FINAL PROVISIONS
These conditions may be updated in later versions of the program; when you open a version with a new text, they will be shown to you again. If any provision is invalid, the others remain in force. Except for mandatory rules protecting you, Italian law applies.

By pressing "I accept" you confirm that you have read and accepted all the points above, that you will use WebSnex only for lawful purposes and that you take full responsibility for how you use it.
"""

_DE = """\
HAFTUNGSAUSSCHLUSS — WebSnex
Version {v} vom {d}

Bitte sorgfältig lesen. Mit "Ich akzeptiere" erklären Sie, diese Bedingungen gelesen, verstanden und vollständig akzeptiert zu haben. Wenn Sie sie nicht akzeptieren, drücken Sie "Ich lehne ab": Das Programm wird beendet und Sie dürfen es nicht verwenden.

1. WAS WEBSNEX IST
WebSnex ist ein Programm zur Sicherung von Webseiten und Webinhalten. Es öffnet einen Firefox-Browser mit einem isolierten Profil, protokolliert jeden Vorgang in einem hashverketteten Audit-Protokoll, speichert Bildschirmfotos, Seitenquelltexte, Netzwerkprotokolle, heruntergeladene Dateien, Videos und auf Wunsch eine Kopie der Pakete des Browsers; es berechnet Datei-Hashes, kann einen Zeitstempel und eine digitale Signatur anbringen und erstellt PDF-Berichte. Es ist ein Hilfsmittel: Es ersetzt nicht Sachkunde, Methode und Urteil der Person, die es verwendet.

2. ZULÄSSIGE NUTZUNG UND VERANTWORTUNG DES NUTZERS
Das Programm darf nur zu rechtmäßigen Zwecken verwendet werden: von einer Justizbehörde angeordnete oder genehmigte Tätigkeiten, berufliche Aufträge, Schutz eigener Rechte oder der Rechte einer Person, die Ihnen einen dokumentierten Auftrag erteilt hat, Forschung und Ausbildung. Allein Sie sind verantwortlich dafür, (a) zu prüfen, dass die Sicherung in Ihrem Land und in den Ländern, in denen sich die Websites und die betroffenen Personen befinden, rechtmäßig ist; (b) die Vorschriften zum Schutz personenbezogener Daten (zum Beispiel die Verordnung (EU) 2016/679), zum Fernmeldegeheimnis, zum Urheberrecht und zum Zugang zu Computersystemen einzuhalten; (c) nicht ohne Berechtigung auf geschützte Bereiche zuzugreifen, keine Schutzmaßnahmen zu umgehen und keine fremden Zugangsdaten zu verwenden; (d) die Nutzungsbedingungen der Websites zu beachten, soweit sie verbindlich sind; (e) Fälle, Beweise, Zertifikate und Sitzungsschlüssel sicher aufzubewahren. Es ist verboten, das Programm zu verwenden, um Personen rechtswidrig zu überwachen, zu belästigen oder Profile über sie zu erstellen.

3. BEWEISWERT
WebSnex hilft, eine Sicherung nachprüfbar zu dokumentieren, garantiert aber nicht, dass die gesammelten Beweise von einem Gericht, einer Behörde oder einer Gegenpartei zugelassen oder als zuverlässig angesehen werden. Der Wert einer Sicherung hängt von der angewandten Methode, den Umständen, der Beweismittelkette und der Bewertung durch die prüfende Person ab. Der Inhalt einer Webseite kann von Zeitpunkt, Standort, Gerät, Sprache, Cookies, Proxy und vielen anderen Faktoren abhängen; eine Website kann verschiedenen Nutzern unterschiedliche Inhalte zeigen. Die Uhr des PCs, Zeitstempel, externe Dienste und Paketkopien haben technische Grenzen. Prüfen Sie stets die Ergebnisse, bewahren Sie die Originale auf und beschreiben Sie in Ihrem Gutachten die angewandte Methode.

4. KEINE GEWÄHRLEISTUNG ("WIE BESEHEN")
SOWEIT NACH GELTENDEM RECHT ZULÄSSIG, WIRD DAS PROGRAMM "WIE BESEHEN" UND "WIE VERFÜGBAR" OHNE JEGLICHE AUSDRÜCKLICHE ODER STILLSCHWEIGENDE GEWÄHRLEISTUNG BEREITGESTELLT, EINSCHLIESSLICH DER GEWÄHRLEISTUNG DER MARKTGÄNGIGKEIT, DER EIGNUNG FÜR EINEN BESTIMMTEN ZWECK, DER NICHTVERLETZUNG VON RECHTEN DRITTER, DER RICHTIGKEIT, VOLLSTÄNDIGKEIT UND UNTERBRECHUNGSFREIEN FUNKTION. ES WIRD NICHT GARANTIERT, DASS DAS PROGRAMM JEDE WEBSITE KORREKT SICHERT, FEHLERFREI IST ODER MIT JEDER VERSION VON WINDOWS, FIREFOX ODER DER EXTERNEN DIENSTE FUNKTIONIERT.

5. HAFTUNGSAUSSCHLUSS
SOFERN NICHT ZWINGEND GESETZLICH VORGESCHRIEBEN, HAFTEN DER AUTOR, MITWIRKENDE ODER VERTREIBER DES PROGRAMMS IN KEINEM FALL IHNEN ODER DRITTEN GEGENÜBER FÜR UNMITTELBARE, MITTELBARE, ZUFÄLLIGE, BESONDERE ODER FOLGESCHÄDEN, EINSCHLIESSLICH VERLUST ODER VERÄNDERUNG VON DATEN UND BEWEISEN, UNVERWERTBARKEIT EINER SICHERUNG, AUSGANG EINES VERFAHRENS, SANKTIONEN, ENTGANGENEN GEWINNS ODER RUFSCHÄDEN, DIE AUS DER NUTZUNG ODER DER UNMÖGLICHKEIT DER NUTZUNG DES PROGRAMMS ENTSTEHEN, SELBST WENN AUF DIE MÖGLICHKEIT SOLCHER SCHÄDEN HINGEWIESEN WURDE. SIE VERPFLICHTEN SICH, DEN AUTOR VON ALLEN ANSPRÜCHEN DRITTER FREIZUSTELLEN, DIE AUS EINER NUTZUNG DES PROGRAMMS ENTGEGEN DIESEN BEDINGUNGEN ODER DEM GESETZ ENTSTEHEN.

6. DATEN, DATENSCHUTZ UND DIENSTE DRITTER
Das Programm läuft auf Ihrem PC und sendet keine Daten an den Autor. Fälle, Beweise und Berichte bleiben in den von Ihnen gewählten Ordnern. Während der Nutzung verbindet sich das Programm mit den besuchten Websites und, sofern aktiviert, mit externen Diensten: NTP-Server für den Zeitabgleich, ein Dienst zur Ermittlung der öffentlichen IP-Adresse, Whois und DNS, Zeitstempeldienste (TSA), Proxys oder das Tor-Netzwerk, die Websites von Mozilla und Wireshark zum Herunterladen der Komponenten. Diese Dienste erhalten Ihre IP-Adresse und die zur Antwort nötigen Daten und unterliegen ihren eigenen Bedingungen und Datenschutzhinweisen. Die Verarbeitung personenbezogener Daten in den Sicherungen liegt in Ihrer alleinigen Verantwortung als Verantwortlicher oder Auftragsverarbeiter.

7. KOMPONENTEN DRITTER
Firefox, Wireshark, pktmon und die vom Programm verwendeten Bibliotheken gehören ihren jeweiligen Inhabern und werden unter ihren eigenen Lizenzen verbreitet, die Sie einhalten müssen. Die genannten Marken gehören ihren jeweiligen Eigentümern; ihre Nennung bedeutet keine Verbindung oder Billigung.

8. ÄNDERUNGEN, ANWENDBARES RECHT UND SCHLUSSBESTIMMUNGEN
Diese Bedingungen können in späteren Versionen des Programms aktualisiert werden; beim Öffnen einer Version mit neuem Text werden sie Ihnen erneut angezeigt. Ist eine Bestimmung unwirksam, bleiben die übrigen wirksam. Vorbehaltlich zwingender Vorschriften zu Ihrem Schutz gilt italienisches Recht.

Mit "Ich akzeptiere" bestätigen Sie, alle vorstehenden Punkte gelesen und akzeptiert zu haben, WebSnex nur zu rechtmäßigen Zwecken zu verwenden und die volle Verantwortung für Ihre Nutzung zu übernehmen.
"""

_FR = """\
AVERTISSEMENT ET EXCLUSION DE RESPONSABILITÉ — WebSnex
Version {v} du {d}

Lisez attentivement. En appuyant sur « J'accepte », vous déclarez avoir lu, compris et accepté intégralement ces conditions. Si vous ne les acceptez pas, appuyez sur « Je refuse » : le programme se ferme et vous ne pouvez pas l'utiliser.

1. QU'EST-CE QUE WEBSNEX
WebSnex est un programme d'acquisition de pages et de contenus web. Il ouvre un navigateur Firefox avec un profil isolé, consigne chaque opération dans un journal d'audit chaîné par hachage, enregistre des captures d'écran, les sources des pages, les journaux réseau, les fichiers téléchargés, des vidéos et, sur demande, une copie des paquets du navigateur ; il calcule les empreintes des fichiers, peut apposer un horodatage et une signature numérique et produit des rapports PDF. C'est un outil d'assistance : il ne remplace pas la compétence, la méthode et le jugement de la personne qui l'utilise.

2. USAGE AUTORISÉ ET RESPONSABILITÉ DE L'UTILISATEUR
Le programme ne doit être utilisé qu'à des fins licites : activités ordonnées ou autorisées par une autorité judiciaire, missions professionnelles, défense de vos propres droits ou de ceux d'une personne qui vous a confié un mandat documenté, recherche et formation. Vous êtes seul responsable : (a) de vérifier que l'acquisition est licite dans votre pays et dans ceux où se trouvent les sites et les personnes concernées ; (b) de respecter les règles sur la protection des données personnelles (par exemple le Règlement UE 2016/679), le secret des communications, le droit d'auteur et l'accès aux systèmes informatiques ; (c) de ne pas accéder sans droit à des zones réservées, de ne pas contourner de mesures de protection et de ne pas utiliser les identifiants d'autrui ; (d) de respecter les conditions d'utilisation des sites, dans la mesure où elles sont contraignantes ; (e) de conserver en sécurité les dossiers, les preuves, les certificats et les clés de session. Il est interdit d'utiliser le programme pour surveiller, harceler ou profiler des personnes en violation de la loi.

3. VALEUR PROBANTE
WebSnex aide à documenter une acquisition de manière vérifiable, mais ne garantit pas que les preuves recueillies seront admises ou jugées fiables par un juge, une autorité ou une partie adverse. La valeur d'une acquisition dépend de la méthode suivie, des circonstances, de la chaîne de conservation et de l'appréciation de celui qui l'examine. Le contenu d'une page web peut dépendre du moment, du lieu, de l'appareil, de la langue, des cookies, du proxy et de nombreux autres facteurs ; un site peut afficher des contenus différents à des utilisateurs différents. L'horloge du PC, les horodatages, les services externes et les copies de paquets ont des limites techniques. Vérifiez toujours les résultats, conservez les originaux et décrivez la méthode utilisée dans votre rapport.

4. AUCUNE GARANTIE (« EN L'ÉTAT »)
DANS TOUTE LA MESURE PERMISE PAR LA LOI APPLICABLE, LE PROGRAMME EST FOURNI « EN L'ÉTAT » ET « SELON DISPONIBILITÉ », SANS GARANTIE D'AUCUNE SORTE, EXPRESSE OU IMPLICITE, Y COMPRIS LES GARANTIES DE QUALITÉ MARCHANDE, D'ADÉQUATION À UN USAGE PARTICULIER, D'ABSENCE DE CONTREFAÇON, D'EXACTITUDE, D'EXHAUSTIVITÉ ET DE FONCTIONNEMENT ININTERROMPU. IL N'EST PAS GARANTI QUE LE PROGRAMME ACQUIÈRE CORRECTEMENT TOUT SITE, QU'IL SOIT EXEMPT D'ERREURS OU QU'IL FONCTIONNE AVEC TOUTE VERSION DE WINDOWS, DE FIREFOX OU DES SERVICES EXTERNES.

5. EXCLUSION DE RESPONSABILITÉ
EN AUCUN CAS, SAUF DISPOSITION IMPÉRATIVE DE LA LOI, L'AUTEUR, LES CONTRIBUTEURS OU LES DISTRIBUTEURS DU PROGRAMME NE POURRONT ÊTRE TENUS RESPONSABLES ENVERS VOUS OU DES TIERS DE TOUT DOMMAGE DIRECT, INDIRECT, ACCESSOIRE, SPÉCIAL OU CONSÉCUTIF, Y COMPRIS LA PERTE OU L'ALTÉRATION DE DONNÉES ET DE PREUVES, L'INUTILISABILITÉ D'UNE ACQUISITION, L'ISSUE D'UNE PROCÉDURE, DES SANCTIONS, UN MANQUE À GAGNER OU UNE ATTEINTE À L'IMAGE, RÉSULTANT DE L'UTILISATION OU DE L'IMPOSSIBILITÉ D'UTILISER LE PROGRAMME, MÊME S'ILS ONT ÉTÉ AVERTIS DE LA POSSIBILITÉ DE TELS DOMMAGES. VOUS VOUS ENGAGEZ À GARANTIR L'AUTEUR CONTRE TOUTE RÉCLAMATION DE TIERS DÉCOULANT D'UNE UTILISATION DU PROGRAMME CONTRAIRE À CES CONDITIONS OU À LA LOI.

6. DONNÉES, VIE PRIVÉE ET SERVICES TIERS
Le programme fonctionne sur votre PC et n'envoie aucune donnée à l'auteur. Les dossiers, les preuves et les rapports restent dans les dossiers que vous choisissez. Pendant l'utilisation, le programme se connecte aux sites que vous visitez et, s'ils sont activés, à des services externes : serveurs NTP pour la vérification de l'heure, service de détection de l'IP publique, whois et DNS, services d'horodatage (TSA), proxys ou réseau Tor, sites de Mozilla et de Wireshark pour télécharger les composants. Ces services reçoivent votre adresse IP et les données nécessaires pour répondre et sont régis par leurs propres conditions et politiques de confidentialité. Le traitement des données personnelles contenues dans les acquisitions relève de votre seule responsabilité, en tant que responsable du traitement ou sous-traitant.

7. COMPOSANTS TIERS
Firefox, Wireshark, pktmon et les bibliothèques utilisées par le programme appartiennent à leurs titulaires respectifs et sont distribués sous leurs propres licences, que vous êtes tenu de respecter. Les marques citées appartiennent à leurs propriétaires respectifs ; leur mention n'implique aucune affiliation ni approbation.

8. MODIFICATIONS, LOI APPLICABLE ET DISPOSITIONS FINALES
Ces conditions peuvent être mises à jour dans les versions ultérieures du programme ; à l'ouverture d'une version avec un nouveau texte, elles vous seront présentées à nouveau. Si une clause était invalide, les autres resteraient en vigueur. Sous réserve des règles impératives qui vous protègent, la loi italienne s'applique.

En appuyant sur « J'accepte », vous confirmez avoir lu et accepté tous les points ci-dessus, n'utiliser WebSnex qu'à des fins licites et assumer l'entière responsabilité de l'usage que vous en faites.
"""

_ES = """\
AVISO Y EXCLUSIÓN DE RESPONSABILIDAD — WebSnex
Versión {v} del {d}

Lea con atención. Al pulsar "Acepto" declara haber leído, comprendido y aceptado íntegramente estas condiciones. Si no las acepta, pulse "Rechazo": el programa se cierra y no puede usarlo.

1. QUÉ ES WEBSNEX
WebSnex es un programa para la adquisición de páginas y contenidos web. Abre un navegador Firefox con un perfil aislado, anota cada operación en un registro de auditoría encadenado con hash, guarda capturas de pantalla, código fuente de las páginas, registros de red, archivos descargados, vídeos y, si se solicita, la copia de los paquetes del navegador; calcula las huellas de los archivos, puede aplicar un sello de tiempo y una firma digital y genera informes PDF. Es una herramienta de apoyo: no sustituye la competencia, el método y el criterio de quien la utiliza.

2. USO PERMITIDO Y RESPONSABILIDAD DEL USUARIO
El programa solo debe usarse con fines lícitos: actividades ordenadas o autorizadas por la autoridad judicial, encargos profesionales, defensa de derechos propios o de quien le haya otorgado un mandato documentado, investigación y formación. Usted es el único responsable de: (a) verificar que la adquisición sea lícita en su país y en aquellos donde se encuentran los sitios y las personas afectadas; (b) cumplir las normas sobre protección de datos personales (por ejemplo, el Reglamento UE 2016/679), secreto de las comunicaciones, derechos de autor y acceso a sistemas informáticos; (c) no acceder sin derecho a áreas reservadas, no eludir medidas de protección y no usar credenciales ajenas; (d) respetar las condiciones de uso de los sitios, en la medida en que sean vinculantes; (e) custodiar de forma segura los casos, las pruebas, los certificados y las claves de sesión. Está prohibido usar el programa para vigilar, acosar o elaborar perfiles de personas infringiendo la ley.

3. VALOR PROBATORIO
WebSnex ayuda a documentar una adquisición de forma verificable, pero no garantiza que las pruebas obtenidas sean admitidas o consideradas fiables por un juez, una autoridad o una parte contraria. El valor de una adquisición depende del método seguido, de las circunstancias, de la cadena de custodia y de la valoración de quien la examina. El contenido de una página web puede depender del momento, la ubicación, el dispositivo, el idioma, las cookies, el proxy y muchos otros factores; un sitio puede mostrar contenidos distintos a usuarios distintos. El reloj del PC, los sellos de tiempo, los servicios externos y las copias de paquetes tienen límites técnicos. Compruebe siempre los resultados, conserve los originales y describa en su informe el método utilizado.

4. SIN GARANTÍA ("TAL CUAL")
EN LA MEDIDA MÁXIMA PERMITIDA POR LA LEY APLICABLE, EL PROGRAMA SE PROPORCIONA "TAL CUAL" Y "SEGÚN DISPONIBILIDAD", SIN GARANTÍA DE NINGÚN TIPO, EXPRESA O IMPLÍCITA, INCLUIDAS LAS GARANTÍAS DE COMERCIABILIDAD, IDONEIDAD PARA UN FIN DETERMINADO, NO INFRACCIÓN, EXACTITUD, INTEGRIDAD Y FUNCIONAMIENTO ININTERRUMPIDO. NO SE GARANTIZA QUE EL PROGRAMA ADQUIERA CORRECTAMENTE CUALQUIER SITIO, QUE ESTÉ LIBRE DE ERRORES NI QUE FUNCIONE CON CUALQUIER VERSIÓN DE WINDOWS, DE FIREFOX O DE LOS SERVICIOS EXTERNOS.

5. EXCLUSIÓN DE RESPONSABILIDAD
EN NINGÚN CASO, SALVO LO IMPUESTO IMPERATIVAMENTE POR LA LEY, EL AUTOR, LOS COLABORADORES O LOS DISTRIBUIDORES DEL PROGRAMA SERÁN RESPONSABLES ANTE USTED O ANTE TERCEROS DE NINGÚN DAÑO DIRECTO, INDIRECTO, INCIDENTAL, ESPECIAL O CONSECUENTE, INCLUIDAS LA PÉRDIDA O ALTERACIÓN DE DATOS Y PRUEBAS, LA INUTILIZABILIDAD DE UNA ADQUISICIÓN, EL RESULTADO DE UN PROCEDIMIENTO, SANCIONES, LUCRO CESANTE O DAÑOS A LA IMAGEN, DERIVADOS DEL USO O DE LA IMPOSIBILIDAD DE USAR EL PROGRAMA, AUNQUE HAYAN SIDO ADVERTIDOS DE LA POSIBILIDAD DE TALES DAÑOS. USTED SE COMPROMETE A MANTENER INDEMNE AL AUTOR FRENTE A CUALQUIER RECLAMACIÓN DE TERCEROS DERIVADA DE UN USO DEL PROGRAMA CONTRARIO A ESTAS CONDICIONES O A LA LEY.

6. DATOS, PRIVACIDAD Y SERVICIOS DE TERCEROS
El programa funciona en su PC y no envía datos al autor. Los casos, las pruebas y los informes permanecen en las carpetas que usted elija. Durante el uso, el programa se conecta a los sitios que visita y, si están activados, a servicios externos: servidores NTP para la comprobación de la hora, servicio de detección de la IP pública, whois y DNS, servicios de sellado de tiempo (TSA), proxies o la red Tor, los sitios de Mozilla y de Wireshark para descargar los componentes. Estos servicios reciben su dirección IP y los datos necesarios para responder y se rigen por sus propias condiciones y políticas de privacidad. El tratamiento de los datos personales contenidos en las adquisiciones es de su exclusiva responsabilidad, como responsable o encargado del tratamiento.

7. COMPONENTES DE TERCEROS
Firefox, Wireshark, pktmon y las bibliotecas que usa el programa pertenecen a sus respectivos titulares y se distribuyen con sus propias licencias, que usted debe respetar. Las marcas citadas pertenecen a sus respectivos propietarios; su uso no implica ninguna afiliación ni aprobación.

8. MODIFICACIONES, LEY APLICABLE Y DISPOSICIONES FINALES
Estas condiciones pueden actualizarse en versiones posteriores del programa; al abrir una versión con un texto nuevo se le volverán a mostrar. Si alguna cláusula fuera inválida, las demás seguirán vigentes. Salvo normas imperativas que le protejan, se aplica la ley italiana.

Al pulsar "Acepto" confirma haber leído y aceptado todos los puntos anteriores, usar WebSnex solo con fines lícitos y asumir toda la responsabilidad por el uso que haga de él.
"""

_NL = """\
DISCLAIMER EN UITSLUITING VAN AANSPRAKELIJKHEID — WebSnex
Versie {v} van {d}

Lees aandachtig. Door op "Ik accepteer" te drukken verklaart u deze voorwaarden te hebben gelezen, begrepen en volledig te hebben aanvaard. Als u ze niet aanvaardt, druk dan op "Ik weiger": het programma sluit af en u mag het niet gebruiken.

1. WAT WEBSNEX IS
WebSnex is een programma voor het vastleggen van webpagina's en webinhoud. Het opent een Firefox-browser met een geïsoleerd profiel, legt elke handeling vast in een met hashes geketend auditlogboek, slaat schermafbeeldingen, paginabroncode, netwerklogboeken, gedownloade bestanden, video's en desgewenst een kopie van de pakketten van de browser op; het berekent bestandshashes, kan een tijdstempel en een digitale handtekening aanbrengen en maakt PDF-rapporten. Het is een hulpmiddel: het vervangt niet de deskundigheid, de methode en het oordeel van de gebruiker.

2. TOEGESTAAN GEBRUIK EN VERANTWOORDELIJKHEID VAN DE GEBRUIKER
Het programma mag alleen voor rechtmatige doeleinden worden gebruikt: activiteiten bevolen of toegestaan door een gerechtelijke autoriteit, beroepsmatige opdrachten, bescherming van eigen rechten of van degene die u een gedocumenteerd mandaat heeft gegeven, onderzoek en opleiding. U alleen bent verantwoordelijk voor: (a) nagaan dat het vastleggen rechtmatig is in uw land en in de landen waar de websites en de betrokken personen zich bevinden; (b) naleving van de regels inzake bescherming van persoonsgegevens (bijvoorbeeld Verordening (EU) 2016/679), het communicatiegeheim, het auteursrecht en de toegang tot computersystemen; (c) geen toegang zonder recht tot afgeschermde delen, geen omzeiling van beveiligingsmaatregelen en geen gebruik van inloggegevens van anderen; (d) naleving van de gebruiksvoorwaarden van de websites, voor zover die bindend zijn; (e) het veilig bewaren van zaken, bewijs, certificaten en sessiesleutels. Het is verboden het programma te gebruiken om personen in strijd met de wet te bespioneren, lastig te vallen of te profileren.

3. BEWIJSWAARDE
WebSnex helpt een vastlegging op controleerbare wijze te documenteren, maar garandeert niet dat het verzamelde bewijs door een rechter, een autoriteit of een tegenpartij wordt toegelaten of betrouwbaar wordt geacht. De waarde van een vastlegging hangt af van de gevolgde methode, de omstandigheden, de bewaarketen en de beoordeling door wie haar onderzoekt. De inhoud van een webpagina kan afhangen van tijdstip, locatie, apparaat, taal, cookies, proxy en vele andere factoren; een website kan verschillende gebruikers verschillende inhoud tonen. De klok van de pc, tijdstempels, externe diensten en pakketkopieën hebben technische beperkingen. Controleer altijd de resultaten, bewaar de originelen en beschrijf in uw rapport de gebruikte methode.

4. GEEN GARANTIE ("AS IS")
VOOR ZOVER MAXIMAAL TOEGESTAAN DOOR HET TOEPASSELIJKE RECHT WORDT HET PROGRAMMA GELEVERD "ZOALS HET IS" EN "ZOALS BESCHIKBAAR", ZONDER ENIGE UITDRUKKELIJKE OF STILZWIJGENDE GARANTIE, MET INBEGRIP VAN GARANTIES VAN VERKOOPBAARHEID, GESCHIKTHEID VOOR EEN BEPAALD DOEL, NIET-INBREUK, NAUWKEURIGHEID, VOLLEDIGHEID EN ONONDERBROKEN WERKING. ER WORDT NIET GEGARANDEERD DAT HET PROGRAMMA ELKE WEBSITE CORRECT VASTLEGT, VRIJ IS VAN FOUTEN OF WERKT MET ELKE VERSIE VAN WINDOWS, FIREFOX OF DE EXTERNE DIENSTEN.

5. UITSLUITING VAN AANSPRAKELIJKHEID
IN GEEN GEVAL, BEHALVE VOOR ZOVER DWINGEND WETTELIJK VOORGESCHREVEN, ZIJN DE AUTEUR, MEDEWERKERS OF DISTRIBUTEURS VAN HET PROGRAMMA AANSPRAKELIJK JEGENS U OF DERDEN VOOR ENIGE DIRECTE, INDIRECTE, INCIDENTELE, BIJZONDERE OF GEVOLGSCHADE, MET INBEGRIP VAN VERLIES OF WIJZIGING VAN GEGEVENS EN BEWIJS, ONBRUIKBAARHEID VAN EEN VASTLEGGING, DE UITKOMST VAN EEN PROCEDURE, SANCTIES, GEDERFDE WINST OF REPUTATIESCHADE, VOORTVLOEIEND UIT HET GEBRUIK OF DE ONMOGELIJKHEID VAN GEBRUIK VAN HET PROGRAMMA, ZELFS INDIEN GEWEZEN OP DE MOGELIJKHEID VAN DERGELIJKE SCHADE. U VERBINDT ZICH ERTOE DE AUTEUR TE VRIJWAREN TEGEN ELKE AANSPRAAK VAN DERDEN DIE VOORTVLOEIT UIT EEN GEBRUIK VAN HET PROGRAMMA IN STRIJD MET DEZE VOORWAARDEN OF DE WET.

6. GEGEVENS, PRIVACY EN DIENSTEN VAN DERDEN
Het programma draait op uw pc en stuurt geen gegevens naar de auteur. Zaken, bewijs en rapporten blijven in de mappen die u kiest. Tijdens het gebruik maakt het programma verbinding met de websites die u bezoekt en, indien ingeschakeld, met externe diensten: NTP-servers voor de tijdcontrole, een dienst om het publieke IP-adres te bepalen, whois en DNS, tijdstempeldiensten (TSA), proxy's of het Tor-netwerk, de websites van Mozilla en Wireshark om onderdelen te downloaden. Deze diensten ontvangen uw IP-adres en de gegevens die nodig zijn om te antwoorden en vallen onder hun eigen voorwaarden en privacyverklaringen. De verwerking van persoonsgegevens in de vastleggingen valt uitsluitend onder uw verantwoordelijkheid, als verwerkingsverantwoordelijke of verwerker.

7. ONDERDELEN VAN DERDEN
Firefox, Wireshark, pktmon en de door het programma gebruikte bibliotheken behoren toe aan hun respectieve eigenaars en worden verspreid onder hun eigen licenties, die u moet naleven. De genoemde merken behoren toe aan hun respectieve eigenaars; het gebruik ervan impliceert geen enkele band of goedkeuring.

8. WIJZIGINGEN, TOEPASSELIJK RECHT EN SLOTBEPALINGEN
Deze voorwaarden kunnen in latere versies van het programma worden bijgewerkt; bij het openen van een versie met een nieuwe tekst worden ze u opnieuw voorgelegd. Is een bepaling ongeldig, dan blijven de andere van kracht. Behoudens dwingende regels ter uwer bescherming is Italiaans recht van toepassing.

Door op "Ik accepteer" te drukken bevestigt u alle bovenstaande punten te hebben gelezen en aanvaard, WebSnex uitsluitend voor rechtmatige doeleinden te gebruiken en de volle verantwoordelijkheid te dragen voor het gebruik dat u ervan maakt.
"""

_PL = """\
ZASTRZEŻENIE I WYŁĄCZENIE ODPOWIEDZIALNOŚCI — WebSnex
Wersja {v} z {d}

Przeczytaj uważnie. Naciskając "Akceptuję", oświadczasz, że przeczytałeś, zrozumiałeś i w pełni zaakceptowałeś niniejsze warunki. Jeśli ich nie akceptujesz, naciśnij "Odrzucam": program zostanie zamknięty i nie możesz z niego korzystać.

1. CZYM JEST WEBSNEX
WebSnex to program do zabezpieczania stron i treści internetowych. Otwiera przeglądarkę Firefox z odizolowanym profilem, zapisuje każdą operację w dzienniku audytu połączonym łańcuchem skrótów, zapisuje zrzuty ekranu, źródła stron, dzienniki sieciowe, pobrane pliki, filmy oraz, na żądanie, kopię pakietów przeglądarki; oblicza skróty plików, może nałożyć znacznik czasu i podpis cyfrowy oraz tworzy raporty PDF. Jest to narzędzie pomocnicze: nie zastępuje wiedzy, metody i osądu osoby, która z niego korzysta.

2. DOZWOLONE UŻYCIE I ODPOWIEDZIALNOŚĆ UŻYTKOWNIKA
Program może być używany wyłącznie w celach zgodnych z prawem: czynności zarządzone lub zatwierdzone przez organ sądowy, zlecenia zawodowe, ochrona własnych praw lub praw osoby, która udzieliła ci udokumentowanego pełnomocnictwa, badania i szkolenia. Wyłącznie ty odpowiadasz za: (a) sprawdzenie, czy zabezpieczenie jest zgodne z prawem w twoim kraju oraz w krajach, w których znajdują się strony i osoby, których dotyczy; (b) przestrzeganie przepisów o ochronie danych osobowych (na przykład rozporządzenia UE 2016/679), tajemnicy komunikacji, prawa autorskiego i dostępu do systemów informatycznych; (c) niedostępowanie bez uprawnień do obszarów zastrzeżonych, nieobchodzenie zabezpieczeń i nieużywanie cudzych danych logowania; (d) przestrzeganie regulaminów stron w zakresie, w jakim są wiążące; (e) bezpieczne przechowywanie spraw, dowodów, certyfikatów i kluczy sesji. Zabronione jest używanie programu do inwigilowania, nękania lub profilowania osób z naruszeniem prawa.

3. WARTOŚĆ DOWODOWA
WebSnex pomaga udokumentować zabezpieczenie w sposób weryfikowalny, ale nie gwarantuje, że zebrane dowody zostaną dopuszczone lub uznane za wiarygodne przez sąd, organ lub stronę przeciwną. Wartość zabezpieczenia zależy od zastosowanej metody, okoliczności, łańcucha dowodowego i oceny osoby, która je bada. Treść strony internetowej może zależeć od czasu, lokalizacji, urządzenia, języka, plików cookie, serwera proxy i wielu innych czynników; strona może pokazywać różnym użytkownikom różne treści. Zegar komputera, znaczniki czasu, usługi zewnętrzne i kopie pakietów mają ograniczenia techniczne. Zawsze sprawdzaj wyniki, zachowuj oryginały i opisuj w swoim opracowaniu zastosowaną metodę.

4. BRAK GWARANCJI ("TAKI, JAKI JEST")
W MAKSYMALNYM ZAKRESIE DOZWOLONYM PRZEZ OBOWIĄZUJĄCE PRAWO PROGRAM JEST UDOSTĘPNIANY "TAKI, JAKI JEST" I "W MIARĘ DOSTĘPNOŚCI", BEZ JAKIEJKOLWIEK GWARANCJI, WYRAŹNEJ LUB DOROZUMIANEJ, W TYM GWARANCJI PRZYDATNOŚCI HANDLOWEJ, PRZYDATNOŚCI DO OKREŚLONEGO CELU, NIENARUSZANIA PRAW, DOKŁADNOŚCI, KOMPLETNOŚCI I NIEPRZERWANEGO DZIAŁANIA. NIE GWARANTUJE SIĘ, ŻE PROGRAM POPRAWNIE ZABEZPIECZY KAŻDĄ STRONĘ, ŻE JEST WOLNY OD BŁĘDÓW ANI ŻE DZIAŁA Z KAŻDĄ WERSJĄ SYSTEMU WINDOWS, PRZEGLĄDARKI FIREFOX LUB USŁUG ZEWNĘTRZNYCH.

5. WYŁĄCZENIE ODPOWIEDZIALNOŚCI
W ŻADNYM WYPADKU, Z WYJĄTKIEM PRZYPADKÓW BEZWZGLĘDNIE WYMAGANYCH PRZEZ PRAWO, AUTOR, WSPÓŁTWÓRCY ANI DYSTRYBUTORZY PROGRAMU NIE PONOSZĄ ODPOWIEDZIALNOŚCI WOBEC CIEBIE ANI OSÓB TRZECICH ZA JAKIEKOLWIEK SZKODY BEZPOŚREDNIE, POŚREDNIE, PRZYPADKOWE, SZCZEGÓLNE LUB WYNIKOWE, W TYM UTRATĘ LUB ZMIANĘ DANYCH I DOWODÓW, NIEPRZYDATNOŚĆ ZABEZPIECZENIA, WYNIK POSTĘPOWANIA, SANKCJE, UTRACONE KORZYŚCI LUB SZKODY WIZERUNKOWE, WYNIKAJĄCE Z UŻYWANIA LUB NIEMOŻNOŚCI UŻYWANIA PROGRAMU, NAWET JEŚLI POINFORMOWANO O MOŻLIWOŚCI TAKICH SZKÓD. ZOBOWIĄZUJESZ SIĘ ZWOLNIĆ AUTORA Z WSZELKICH ROSZCZEŃ OSÓB TRZECICH WYNIKAJĄCYCH Z UŻYWANIA PROGRAMU NIEZGODNIE Z NINIEJSZYMI WARUNKAMI LUB PRAWEM.

6. DANE, PRYWATNOŚĆ I USŁUGI STRON TRZECICH
Program działa na twoim komputerze i nie wysyła żadnych danych autorowi. Sprawy, dowody i raporty pozostają w wybranych przez ciebie folderach. Podczas pracy program łączy się z odwiedzanymi stronami oraz, jeśli są włączone, z usługami zewnętrznymi: serwerami NTP do sprawdzania czasu, usługą wykrywania publicznego adresu IP, whois i DNS, usługami znakowania czasem (TSA), serwerami proxy lub siecią Tor, stronami Mozilli i Wiresharka w celu pobrania komponentów. Usługi te otrzymują twój adres IP i dane potrzebne do odpowiedzi i podlegają własnym warunkom i politykom prywatności. Przetwarzanie danych osobowych zawartych w zabezpieczeniach odbywa się na twoją wyłączną odpowiedzialność, jako administratora lub podmiotu przetwarzającego.

7. KOMPONENTY STRON TRZECICH
Firefox, Wireshark, pktmon i biblioteki używane przez program należą do ich właścicieli i są rozpowszechniane na własnych licencjach, których musisz przestrzegać. Wymienione znaki towarowe należą do ich właścicieli; ich użycie nie oznacza żadnego powiązania ani poparcia.

8. ZMIANY, PRAWO WŁAŚCIWE I POSTANOWIENIA KOŃCOWE
Niniejsze warunki mogą zostać zaktualizowane w kolejnych wersjach programu; przy otwarciu wersji z nowym tekstem zostaną ci przedstawione ponownie. Jeśli którekolwiek postanowienie okaże się nieważne, pozostałe pozostają w mocy. Z zastrzeżeniem bezwzględnie obowiązujących przepisów chroniących ciebie, zastosowanie ma prawo włoskie.

Naciskając "Akceptuję", potwierdzasz, że przeczytałeś i zaakceptowałeś wszystkie powyższe punkty, że będziesz używać WebSnex wyłącznie w celach zgodnych z prawem i że ponosisz pełną odpowiedzialność za sposób, w jaki z niego korzystasz.
"""

_EL = """\
ΑΠΟΠΟΙΗΣΗ ΚΑΙ ΑΠΟΚΛΕΙΣΜΟΣ ΕΥΘΥΝΗΣ — WebSnex
Έκδοση {v} της {d}

Διαβάστε προσεκτικά. Πατώντας "Αποδέχομαι" δηλώνετε ότι διαβάσατε, κατανοήσατε και αποδεχθήκατε πλήρως τους παρόντες όρους. Αν δεν τους αποδέχεστε, πατήστε "Απορρίπτω": το πρόγραμμα κλείνει και δεν μπορείτε να το χρησιμοποιήσετε.

1. ΤΙ ΕΙΝΑΙ ΤΟ WEBSNEX
Το WebSnex είναι πρόγραμμα για τη λήψη ιστοσελίδων και διαδικτυακού περιεχομένου. Ανοίγει έναν περιηγητή Firefox με απομονωμένο προφίλ, καταγράφει κάθε ενέργεια σε αρχείο ελέγχου συνδεδεμένο με αλυσίδα hash, αποθηκεύει στιγμιότυπα, πηγαίο κώδικα σελίδων, αρχεία καταγραφής δικτύου, αρχεία που λήφθηκαν, βίντεο και, εφόσον ζητηθεί, αντίγραφο των πακέτων του περιηγητή· υπολογίζει τα αποτυπώματα των αρχείων, μπορεί να εφαρμόσει χρονοσήμανση και ψηφιακή υπογραφή και παράγει αναφορές PDF. Είναι εργαλείο υποστήριξης: δεν αντικαθιστά την εμπειρογνωμοσύνη, τη μέθοδο και την κρίση του χρήστη.

2. ΕΠΙΤΡΕΠΟΜΕΝΗ ΧΡΗΣΗ ΚΑΙ ΕΥΘΥΝΗ ΤΟΥ ΧΡΗΣΤΗ
Το πρόγραμμα επιτρέπεται να χρησιμοποιείται μόνο για νόμιμους σκοπούς: ενέργειες που διατάσσονται ή εγκρίνονται από δικαστική αρχή, επαγγελματικές αναθέσεις, προστασία δικών σας δικαιωμάτων ή εκείνου που σας έδωσε τεκμηριωμένη εντολή, έρευνα και εκπαίδευση. Μόνο εσείς είστε υπεύθυνοι για: (α) τον έλεγχο ότι η λήψη είναι νόμιμη στη χώρα σας και στις χώρες όπου βρίσκονται οι ιστότοποι και τα ενδιαφερόμενα πρόσωπα· (β) την τήρηση των κανόνων για την προστασία δεδομένων προσωπικού χαρακτήρα (για παράδειγμα τον Κανονισμό ΕΕ 2016/679), το απόρρητο των επικοινωνιών, την πνευματική ιδιοκτησία και την πρόσβαση σε πληροφοριακά συστήματα· (γ) τη μη πρόσβαση χωρίς δικαίωμα σε περιορισμένες περιοχές, τη μη παράκαμψη μέτρων προστασίας και τη μη χρήση διαπιστευτηρίων τρίτων· (δ) την τήρηση των όρων χρήσης των ιστοτόπων, στον βαθμό που είναι δεσμευτικοί· (ε) την ασφαλή φύλαξη των υποθέσεων, των αποδείξεων, των πιστοποιητικών και των κλειδιών συνεδρίας. Απαγορεύεται η χρήση του προγράμματος για παρακολούθηση, παρενόχληση ή κατάρτιση προφίλ προσώπων κατά παράβαση του νόμου.

3. ΑΠΟΔΕΙΚΤΙΚΗ ΑΞΙΑ
Το WebSnex βοηθά στην επαληθεύσιμη τεκμηρίωση μιας λήψης, αλλά δεν εγγυάται ότι τα αποδεικτικά στοιχεία θα γίνουν δεκτά ή θα θεωρηθούν αξιόπιστα από δικαστή, αρχή ή αντίδικο. Η αξία μιας λήψης εξαρτάται από τη μέθοδο, τις περιστάσεις, την αλυσίδα επιμέλειας και την εκτίμηση εκείνου που την εξετάζει. Το περιεχόμενο μιας ιστοσελίδας μπορεί να εξαρτάται από τη χρονική στιγμή, την τοποθεσία, τη συσκευή, τη γλώσσα, τα cookies, τον διακομιστή μεσολάβησης και πολλούς άλλους παράγοντες· ένας ιστότοπος μπορεί να δείχνει διαφορετικό περιεχόμενο σε διαφορετικούς χρήστες. Το ρολόι του υπολογιστή, οι χρονοσημάνσεις, οι εξωτερικές υπηρεσίες και τα αντίγραφα πακέτων έχουν τεχνικά όρια. Ελέγχετε πάντα τα αποτελέσματα, διατηρείτε τα πρωτότυπα και περιγράφετε στην έκθεσή σας τη μέθοδο που χρησιμοποιήσατε.

4. ΚΑΜΙΑ ΕΓΓΥΗΣΗ ("ΩΣ ΕΧΕΙ")
ΣΤΟ ΜΕΓΙΣΤΟ ΒΑΘΜΟ ΠΟΥ ΕΠΙΤΡΕΠΕΙ Ο ΙΣΧΥΩΝ ΝΟΜΟΣ, ΤΟ ΠΡΟΓΡΑΜΜΑ ΠΑΡΕΧΕΤΑΙ "ΩΣ ΕΧΕΙ" ΚΑΙ "ΩΣ ΔΙΑΤΙΘΕΤΑΙ", ΧΩΡΙΣ ΚΑΜΙΑ ΡΗΤΗ Ή ΣΙΩΠΗΡΗ ΕΓΓΥΗΣΗ, ΣΥΜΠΕΡΙΛΑΜΒΑΝΟΜΕΝΩΝ ΤΩΝ ΕΓΓΥΗΣΕΩΝ ΕΜΠΟΡΕΥΣΙΜΟΤΗΤΑΣ, ΚΑΤΑΛΛΗΛΟΤΗΤΑΣ ΓΙΑ ΣΥΓΚΕΚΡΙΜΕΝΟ ΣΚΟΠΟ, ΜΗ ΠΑΡΑΒΙΑΣΗΣ, ΑΚΡΙΒΕΙΑΣ, ΠΛΗΡΟΤΗΤΑΣ ΚΑΙ ΑΔΙΑΛΕΙΠΤΗΣ ΛΕΙΤΟΥΡΓΙΑΣ. ΔΕΝ ΕΓΓΥΑΤΑΙ ΟΤΙ ΤΟ ΠΡΟΓΡΑΜΜΑ ΘΑ ΛΑΜΒΑΝΕΙ ΣΩΣΤΑ ΚΑΘΕ ΙΣΤΟΤΟΠΟ, ΟΤΙ ΕΙΝΑΙ ΑΠΑΛΛΑΓΜΕΝΟ ΑΠΟ ΣΦΑΛΜΑΤΑ Ή ΟΤΙ ΛΕΙΤΟΥΡΓΕΙ ΜΕ ΚΑΘΕ ΕΚΔΟΣΗ ΤΩΝ WINDOWS, ΤΟΥ FIREFOX Ή ΤΩΝ ΕΞΩΤΕΡΙΚΩΝ ΥΠΗΡΕΣΙΩΝ.

5. ΑΠΟΚΛΕΙΣΜΟΣ ΕΥΘΥΝΗΣ
ΣΕ ΚΑΜΙΑ ΠΕΡΙΠΤΩΣΗ, ΕΚΤΟΣ ΑΝ ΕΠΙΒΑΛΛΕΤΑΙ ΑΝΑΓΚΑΣΤΙΚΑ ΑΠΟ ΤΟ ΝΟΜΟ, Ο ΔΗΜΙΟΥΡΓΟΣ, ΟΙ ΣΥΝΕΡΓΑΤΕΣ Ή ΟΙ ΔΙΑΝΟΜΕΙΣ ΤΟΥ ΠΡΟΓΡΑΜΜΑΤΟΣ ΔΕΝ ΕΥΘΥΝΟΝΤΑΙ ΑΠΕΝΑΝΤΙ ΣΑΣ Ή ΣΕ ΤΡΙΤΟΥΣ ΓΙΑ ΟΠΟΙΑΔΗΠΟΤΕ ΑΜΕΣΗ, ΕΜΜΕΣΗ, ΤΥΧΑΙΑ, ΕΙΔΙΚΗ Ή ΑΠΟΘΕΤΙΚΗ ΖΗΜΙΑ, ΣΥΜΠΕΡΙΛΑΜΒΑΝΟΜΕΝΩΝ ΤΗΣ ΑΠΩΛΕΙΑΣ Ή ΑΛΛΟΙΩΣΗΣ ΔΕΔΟΜΕΝΩΝ ΚΑΙ ΑΠΟΔΕΙΞΕΩΝ, ΤΗΣ ΑΧΡΗΣΤΙΑΣ ΜΙΑΣ ΛΗΨΗΣ, ΤΗΣ ΕΚΒΑΣΗΣ ΜΙΑΣ ΔΙΑΔΙΚΑΣΙΑΣ, ΚΥΡΩΣΕΩΝ, ΔΙΑΦΥΓΟΝΤΩΝ ΚΕΡΔΩΝ Ή ΒΛΑΒΗΣ ΦΗΜΗΣ, ΠΟΥ ΠΡΟΚΥΠΤΕΙ ΑΠΟ ΤΗ ΧΡΗΣΗ Ή ΤΗΝ ΑΔΥΝΑΜΙΑ ΧΡΗΣΗΣ ΤΟΥ ΠΡΟΓΡΑΜΜΑΤΟΣ, ΑΚΟΜΗ ΚΙ ΑΝ ΕΧΟΥΝ ΕΝΗΜΕΡΩΘΕΙ ΓΙΑ ΤΗΝ ΠΙΘΑΝΟΤΗΤΑ ΤΕΤΟΙΩΝ ΖΗΜΙΩΝ. ΔΕΣΜΕΥΕΣΤΕ ΝΑ ΑΠΟΖΗΜΙΩΣΕΤΕ ΤΟΝ ΔΗΜΙΟΥΡΓΟ ΓΙΑ ΚΑΘΕ ΑΞΙΩΣΗ ΤΡΙΤΩΝ ΠΟΥ ΠΡΟΚΥΠΤΕΙ ΑΠΟ ΧΡΗΣΗ ΤΟΥ ΠΡΟΓΡΑΜΜΑΤΟΣ ΑΝΤΙΘΕΤΗ ΜΕ ΤΟΥΣ ΠΑΡΟΝΤΕΣ ΟΡΟΥΣ Ή ΜΕ ΤΟ ΝΟΜΟ.

6. ΔΕΔΟΜΕΝΑ, ΙΔΙΩΤΙΚΟΤΗΤΑ ΚΑΙ ΥΠΗΡΕΣΙΕΣ ΤΡΙΤΩΝ
Το πρόγραμμα λειτουργεί στον υπολογιστή σας και δεν στέλνει δεδομένα στον δημιουργό. Οι υποθέσεις, οι αποδείξεις και οι αναφορές παραμένουν στους φακέλους που επιλέγετε. Κατά τη χρήση, το πρόγραμμα συνδέεται με τους ιστοτόπους που επισκέπτεστε και, εφόσον είναι ενεργοποιημένες, με εξωτερικές υπηρεσίες: διακομιστές NTP για τον έλεγχο της ώρας, υπηρεσία εντοπισμού της δημόσιας διεύθυνσης IP, whois και DNS, υπηρεσίες χρονοσήμανσης (TSA), διακομιστές μεσολάβησης ή το δίκτυο Tor, τους ιστοτόπους της Mozilla και του Wireshark για τη λήψη των στοιχείων. Οι υπηρεσίες αυτές λαμβάνουν τη διεύθυνση IP σας και τα δεδομένα που χρειάζονται για να απαντήσουν και διέπονται από τους δικούς τους όρους και πολιτικές απορρήτου. Η επεξεργασία των δεδομένων προσωπικού χαρακτήρα που περιέχονται στις λήψεις είναι αποκλειστικά δική σας ευθύνη, ως υπευθύνου ή εκτελούντος την επεξεργασία.

7. ΣΤΟΙΧΕΙΑ ΤΡΙΤΩΝ
Το Firefox, το Wireshark, το pktmon και οι βιβλιοθήκες που χρησιμοποιεί το πρόγραμμα ανήκουν στους αντίστοιχους δικαιούχους και διανέμονται με τις δικές τους άδειες, τις οποίες οφείλετε να τηρείτε. Τα εμπορικά σήματα που αναφέρονται ανήκουν στους αντίστοιχους κατόχους τους· η χρήση τους δεν συνεπάγεται καμία σύνδεση ή έγκριση.

8. ΤΡΟΠΟΠΟΙΗΣΕΙΣ, ΕΦΑΡΜΟΣΤΕΟ ΔΙΚΑΙΟ ΚΑΙ ΤΕΛΙΚΕΣ ΔΙΑΤΑΞΕΙΣ
Οι παρόντες όροι μπορεί να ενημερωθούν σε επόμενες εκδόσεις του προγράμματος· όταν ανοίξετε μια έκδοση με νέο κείμενο, θα σας προταθούν ξανά. Αν κάποια διάταξη είναι άκυρη, οι υπόλοιπες παραμένουν σε ισχύ. Με την επιφύλαξη αναγκαστικών κανόνων για την προστασία σας, εφαρμόζεται το ιταλικό δίκαιο.

Πατώντας "Αποδέχομαι" επιβεβαιώνετε ότι διαβάσατε και αποδεχθήκατε όλα τα παραπάνω σημεία, ότι θα χρησιμοποιείτε το WebSnex μόνο για νόμιμους σκοπούς και ότι αναλαμβάνετε πλήρως την ευθύνη για τη χρήση του.
"""

_SQ = """\
MOHIM DHE PËRJASHTIM I PËRGJEGJËSISË — WebSnex
Versioni {v} i {d}

Lexoni me kujdes. Duke shtypur "Pranoj" deklaroni se i keni lexuar, kuptuar dhe pranuar plotësisht këto kushte. Nëse nuk i pranoni, shtypni "Refuzoj": programi mbyllet dhe nuk mund ta përdorni.

1. ÇFARË ËSHTË WEBSNEX
WebSnex është një program për marrjen e faqeve dhe përmbajtjeve web. Hap një shfletues Firefox me profil të izoluar, regjistron çdo veprim në një regjistër auditimi të lidhur me zinxhir hash-esh, ruan pamje ekrani, kodin burimor të faqeve, regjistrat e rrjetit, skedarët e shkarkuar, video dhe, nëse kërkohet, kopjen e paketave të shfletuesit; llogarit gjurmët e skedarëve, mund të vendosë vulë kohore dhe nënshkrim dixhital dhe krijon raporte PDF. Është mjet ndihmës: nuk zëvendëson aftësinë, metodën dhe gjykimin e personit që e përdor.

2. PËRDORIMI I LEJUAR DHE PËRGJEGJËSIA E PËRDORUESIT
Programi duhet të përdoret vetëm për qëllime të ligjshme: veprimtari të urdhëruara ose të autorizuara nga autoriteti gjyqësor, detyra profesionale, mbrojtje e të drejtave tuaja ose të atij që ju ka dhënë mandat të dokumentuar, kërkim dhe trajnim. Vetëm ju jeni përgjegjës për: (a) verifikimin që marrja është e ligjshme në vendin tuaj dhe në vendet ku ndodhen faqet dhe personat e interesuar; (b) respektimin e rregullave për mbrojtjen e të dhënave personale (për shembull Rregullorja BE 2016/679), fshehtësinë e komunikimeve, të drejtën e autorit dhe aksesin në sistemet informatike; (c) mos hyrjen pa të drejtë në zona të rezervuara, mos anashkalimin e masave mbrojtëse dhe mos përdorimin e kredencialeve të të tjerëve; (d) respektimin e kushteve të përdorimit të faqeve, për aq sa janë detyruese; (e) ruajtjen e sigurt të çështjeve, provave, certifikatave dhe çelësave të sesionit. Ndalohet përdorimi i programit për të mbikëqyrur, ngacmuar ose profilizuar persona në shkelje të ligjit.

3. VLERA PROVUESE
WebSnex ndihmon të dokumentohet një marrje në mënyrë të verifikueshme, por nuk garanton që provat e mbledhura do të pranohen ose do të konsiderohen të besueshme nga një gjykatës, një autoritet ose një palë kundërshtare. Vlera e një marrjeje varet nga metoda e ndjekur, rrethanat, zinxhiri i ruajtjes dhe vlerësimi i atij që e shqyrton. Përmbajtja e një faqeje web mund të varet nga koha, vendndodhja, pajisja, gjuha, cookies, proxy dhe shumë faktorë të tjerë; një faqe mund t'u shfaqë përmbajtje të ndryshme përdoruesve të ndryshëm. Ora e kompjuterit, vulat kohore, shërbimet e jashtme dhe kopjet e paketave kanë kufij teknikë. Kontrolloni gjithmonë rezultatet, ruani origjinalet dhe përshkruani në raportin tuaj metodën e përdorur.

4. ASNJË GARANCI ("SIÇ ËSHTË")
NË MASËN MAKSIMALE TË LEJUAR NGA LIGJI I ZBATUESHËM, PROGRAMI OFROHET "SIÇ ËSHTË" DHE "SIÇ ËSHTË I DISPONUESHËM", PA ASNJË LLOJ GARANCIE, TË SHPREHUR APO TË NËNKUPTUAR, PËRFSHIRË GARANCITË E TREGTUESHMËRISË, PËRSHTATSHMËRISË PËR NJË QËLLIM TË CAKTUAR, MOSSHKELJES, SAKTËSISË, PLOTËSISË DHE FUNKSIONIMIT TË PANDËRPRERË. NUK GARANTOHET QË PROGRAMI TË MARRË SAKTË ÇDO FAQE, TË JETË PA GABIME OSE TË FUNKSIONOJË ME ÇDO VERSION TË WINDOWS, TË FIREFOX OSE TË SHËRBIMEVE TË JASHTME.

5. PËRJASHTIMI I PËRGJEGJËSISË
NË ASNJË RAST, PËRVEÇ RASTEVE TË DETYRUESHME SIPAS LIGJIT, AUTORI, BASHKËPUNËTORËT OSE SHPËRNDARËSIT E PROGRAMIT NUK MBAJNË PËRGJEGJËSI NDAJ JUSH OSE PALËVE TË TRETA PËR ÇFARËDO DËMI TË DREJTPËRDREJTË, TË TËRTHORTË, RASTËSOR, TË VEÇANTË OSE PASOJË, PËRFSHIRË HUMBJEN OSE NDRYSHIMIN E TË DHËNAVE DHE PROVAVE, PAPËRDORSHMËRINË E NJË MARRJEJE, PËRFUNDIMIN E NJË PROCEDURE, SANKSIONE, FITIME TË HUMBURA OSE DËME NË IMAZH, QË RRJEDHIN NGA PËRDORIMI OSE PAMUNDËSIA E PËRDORIMIT TË PROGRAMIT, EDHE NËSE JANË NJOFTUAR PËR MUNDËSINË E DËMEVE TË TILLA. JU ANGAZHOHENI TA MBANI AUTORIN TË PADËMTUAR NGA ÇDO PRETENDIM I PALËVE TË TRETA QË RRJEDH NGA NJË PËRDORIM I PROGRAMIT NË KUNDËRSHTIM ME KËTO KUSHTE OSE ME LIGJIN.

6. TË DHËNAT, PRIVATËSIA DHE SHËRBIMET E PALËVE TË TRETA
Programi punon në kompjuterin tuaj dhe nuk i dërgon të dhëna autorit. Çështjet, provat dhe raportet mbeten në dosjet që zgjidhni. Gjatë përdorimit, programi lidhet me faqet që vizitoni dhe, nëse janë aktivizuar, me shërbime të jashtme: serverë NTP për kontrollin e orës, shërbim për zbulimin e IP-së publike, whois dhe DNS, shërbime të vulës kohore (TSA), proxy ose rrjeti Tor, faqet e Mozilla-s dhe të Wireshark për shkarkimin e komponentëve. Këto shërbime marrin adresën tuaj IP dhe të dhënat e nevojshme për t'u përgjigjur dhe rregullohen nga kushtet dhe politikat e tyre të privatësisë. Përpunimi i të dhënave personale që përmbajnë marrjet është vetëm nën përgjegjësinë tuaj, si kontrollues ose përpunues i të dhënave.

7. KOMPONENTË TË PALËVE TË TRETA
Firefox, Wireshark, pktmon dhe libraritë që përdor programi u përkasin zotëruesve përkatës dhe shpërndahen me licencat e tyre, të cilat jeni të detyruar t'i respektoni. Markat e përmendura u përkasin pronarëve përkatës; përdorimi i tyre nuk nënkupton asnjë lidhje apo miratim.

8. NDRYSHIMET, LIGJI I ZBATUESHËM DHE DISPOZITAT PËRFUNDIMTARE
Këto kushte mund të përditësohen në versionet e mëvonshme të programit; kur të hapni një version me tekst të ri, do t'ju paraqiten përsëri. Nëse një dispozitë është e pavlefshme, të tjerat mbeten në fuqi. Me përjashtim të rregullave detyruese për mbrojtjen tuaj, zbatohet ligji italian.

Duke shtypur "Pranoj" konfirmoni se i keni lexuar dhe pranuar të gjitha pikat e mësipërme, se do ta përdorni WebSnex vetëm për qëllime të ligjshme dhe se merrni përsipër përgjegjësinë e plotë për mënyrën se si e përdorni.
"""

TEXTS = {"it": _IT, "en": _EN, "de": _DE, "fr": _FR, "es": _ES, "nl": _NL, "pl": _PL, "el": _EL, "sq": _SQ}

# (titolo, Accetto, Rifiuto, Scegli la lingua, nota sotto il testo)
LABELS = {
    "it": ("Disclaimer", "Accetto", "Rifiuto", "Scegli la lingua", "Leggi il testo fino in fondo: con Rifiuto il programma si chiude."),
    "en": ("Disclaimer", "I accept", "I decline", "Choose your language", "Read the text to the end: with Decline the program closes."),
    "de": ("Haftungsausschluss", "Ich akzeptiere", "Ich lehne ab", "Sprache wählen", "Lesen Sie den Text bis zum Ende: mit Ablehnen wird das Programm beendet."),
    "fr": ("Avertissement", "J'accepte", "Je refuse", "Choisissez la langue", "Lisez le texte jusqu'au bout : avec Refuser, le programme se ferme."),
    "es": ("Aviso legal", "Acepto", "Rechazo", "Elija el idioma", "Lea el texto hasta el final: con Rechazo el programa se cierra."),
    "nl": ("Disclaimer", "Ik accepteer", "Ik weiger", "Kies uw taal", "Lees de tekst tot het einde: met Weigeren sluit het programma af."),
    "pl": ("Zastrzeżenie", "Akceptuję", "Odrzucam", "Wybierz język", "Przeczytaj tekst do końca: po Odrzucam program się zamknie."),
    "el": ("Αποποίηση ευθύνης", "Αποδέχομαι", "Απορρίπτω", "Επιλέξτε γλώσσα", "Διαβάστε το κείμενο μέχρι το τέλος: με Απορρίπτω το πρόγραμμα κλείνει."),
    "sq": ("Mohim përgjegjësie", "Pranoj", "Refuzoj", "Zgjidhni gjuhën", "Lexoni tekstin deri në fund: me Refuzoj programi mbyllet."),
}


def text(lang: str) -> str:
    """Il testo completo del disclaimer nella lingua (italiano se la lingua non c'e')."""
    return TEXTS.get(lang, _IT).format(v=TERMS_VERSION, d=TERMS_DATE)


def labels(lang: str) -> tuple[str, str, str, str, str]:
    """(titolo, Accetto, Rifiuto, Scegli la lingua, nota) nella lingua."""
    return LABELS.get(lang, LABELS["it"])
