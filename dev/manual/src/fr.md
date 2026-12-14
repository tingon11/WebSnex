# Manuel de WebSnex

WebSnex acquiert des pages web à des fins probatoires. Il ouvre un navigateur forensique isolé (Firefox ESR piloté par WebDriver BiDi), fixe les preuves choisies par l'opérateur (captures d'écran, sources des pages, journal réseau, fichiers téléchargés), consigne chaque opération dans un journal d'audit chaîné par hachage et clôt chaque session par un manifeste des empreintes, un horodatage qualifié et, si vous le souhaitez, la signature de l'opérateur. Les dossiers se clôturent par un scellé et les rapports PDF définitifs, puis s'archivent dans un zip vérifié.

Ce manuel décrit chaque écran et chaque réglage, puis suit pas à pas une acquisition complète du site https://www.bbc.com/.

> Les images montrent un **dossier de démonstration** (DEMO-001/2026, « Opérateur Démo », dossier `C:\WebSnex-Demo`) : les données sont fictives et servent uniquement d'exemple. Les numéros rouges des images correspondent aux numéros entre parenthèses du texte, par exemple (3).

## Sommaire

1. [Premier démarrage : langue et avertissement](#1-premier-démarrage-langue-et-avertissement)
2. [La fenêtre principale](#2-la-fenêtre-principale)
3. [La configuration](#3-la-configuration)
4. [Exemple complet : acquisition de www.bbc.com](#4-exemple-complet-acquisition-de-wwwbbccom)
5. [Contenu du dossier](#5-contenu-du-dossier)
6. [Ce que WebSnex fait sur la page cible](#6-ce-que-websnex-fait-sur-la-page-cible)
7. [Bonnes pratiques et problèmes fréquents](#7-bonnes-pratiques-et-problèmes-fréquents)

## 1. Premier démarrage : langue et avertissement

WebSnex est portable : il ne s'installe pas. Lancez `WebSnex.exe` (ou, depuis les sources, `python gui.py`) depuis son dossier, même depuis une clé USB. Configuration, composants téléchargés, fichiers temporaires et dossiers restent dans le dossier du programme.

Au premier démarrage, WebSnex demande la langue. Le choix vaut pour l'interface et pour les rapports PDF et peut être modifié à tout moment dans l'onglet [[=Generale]] de la configuration.

![Choix de la langue au premier démarrage]({IMG}/01_lingua.png)

L'avertissement apparaît ensuite dans la langue choisie. Lisez-le jusqu'au bout : avec [[terms:1]] (1) le programme démarre et la version acceptée est notée dans `config.json` ; avec [[terms:2]] (2) le programme se ferme. Si le texte change dans une version future, il vous sera demandé à nouveau. Le texte reste consultable avec le bouton [[Disclaimer]] de l'onglet [[=Generale]].

![Avertissement]({IMG}/02_disclaimer.png)

## 2. La fenêtre principale

![La fenêtre principale]({IMG}/03_principale.png)

La fenêtre principale comporte trois parties : la colonne des commandes à gauche, la zone de travail au centre et une barre d'état en bas.

**[[=Lavoro]]** (en haut à gauche) :

- (1) [[☰  Casi]] : la liste des dossiers, avec les commandes pour les ouvrir, les consulter, les contrôler, les sceller, les archiver et les exporter.
- (2) [[▸  Caso corrente]] : les données du dossier en cours et le lancement d'une nouvelle session dans le navigateur forensique.
- (3) [[⚙  Configurazione]] : les onglets des réglages (chapitre 3).

**[[=Strumenti]]** :

- (4) [[Salva configurazione]] : écrit les réglages dans `config.json`. Ils sont aussi enregistrés au démarrage de chaque session et à la fermeture du programme.
- (5) [[Apri cartella dei casi]] : ouvre le dossier des dossiers dans l'Explorateur de fichiers.
- (6) [[📖  Manuale]] : ouvre ce manuel dans une fenêtre, avec la table des chapitres et la recherche (Ctrl+F).

**[[=Verifiche]]** :

- (7) [[◷  Confronta l'ora con NTP]] : compare l'horloge du PC avec le serveur NTP indiqué dans l'onglet [[=Tempo e firma]] et affiche l'écart.
- (8) [[Aggiorna lo stato dei componenti]] : recherche de nouveau Firefox et les autres composants (utile après un téléchargement).

**[[=Stato]]** (9) : cinq voyants indiquent si tout est prêt. *GECKO* est la version de Firefox trouvée, *[[=CANALE]]* son canal de diffusion (ESR est recommandé pour des acquisitions reproductibles), *[[=RETE]]* la sortie réseau du navigateur forensique, *[[=ORA]]* l'écart de l'horloge par rapport à NTP, *[[=DISCO]]* indique si le dossier des dossiers est accessible en écriture. Vert = correct, jaune = à vérifier, rouge = à corriger.

Dans l'en-tête, la case (10) affiche le numéro du dossier en cours et, à droite, (11) l'état du navigateur forensique (arrêté, en démarrage, acquisition en cours, fermeture). La barre du bas (12) indique le résultat de la dernière opération ; à droite figurent le système d'exploitation et les coordonnées de l'auteur.

Les onglets de configuration et le dossier en cours affichent aussi cinq cadres de synthèse : dossier, opérateur, moteur (version de Firefox), sortie réseau et horloge. Ce qui manque encore est en jaune.

## 3. La configuration

Appuyez sur (3) [[⚙  Configurazione]] et choisissez un onglet. Chaque onglet est décrit ci-dessous avec tous ses éléments. L'exemple de ce manuel utilise : logo et en-tête de l'organisme, signature du manifeste **désactivée** (aucun certificat chargé), archive HAR et vidéo **désactivées**, tout le reste selon les réglages par défaut.

### 3.1 Général

![Onglet Général]({IMG}/04_generale.png)

Cadre **[[=Intestazione dei report]]** : le logo et trois lignes de la société, de l'organisme ou du service de l'opérateur. Ils apparaissent en grand sur la couverture des rapports PDF et en petit dans l'en-tête de chaque page.

- (1) L'onglet [[=Generale]].
- (2) [[=Logo]] : le chemin du logo. Il se choisit avec (3) [[Sfoglia…]] (PNG ou JPG ; fond transparent conseillé). Le fichier est copié dans le dossier `branding` du programme et son empreinte est notée dans le rapport. Dans l'exemple, c'est le logo d'OSInt Info.
- (4) L'aperçu du logo choisi.
- (5) [[=Riga 1]], (6) [[=Riga 2]], (7) [[=Riga 3]] : les lignes de l'en-tête, par exemple organisme, service et site. Dans l'exemple, la ligne 1 est « OSInt Info » et les autres restent vides.
- (8) [[Rimuovi il logo]] : retire le logo des rapports.

Cadre **[[=I casi]]** : un rappel du fonctionnement des dossiers (ils restent ouverts jusqu'à ce que vous les fermiez et les scelliez depuis la page [[=Casi]]).

Cadre **[[=Lingua]]** :

- (9) La langue de l'interface et des rapports PDF. Le changement s'applique immédiatement (la fenêtre est reconstruite dans la nouvelle langue) ; les rapports déjà créés restent dans leur langue. Pendant une session d'acquisition, la langue ne peut pas être modifiée.
- (10) [[Disclaimer]] : affiche à nouveau l'avertissement accepté au premier démarrage.

### 3.2 Destination

![Onglet Destination]({IMG}/05_destinazione.png)

- (1) L'onglet [[=Destinazione]].
- (2) [[=Cartella]] : l'emplacement où naissent les dossiers. Chaque dossier possède son propre répertoire avec le journal d'audit (`audit.jsonl`) ; à l'intérieur, chaque session a un répertoire daté et horodaté, jamais réutilisé. Vide = le dossier `cases` à côté du programme.
- (3) [[Sfoglia…]] : choisit un autre emplacement (par exemple un disque externe réservé aux preuves).

### 3.3 Chemin réseau

![Onglet Chemin réseau]({IMG}/06_rete.png)

Cadre **[[=Da dove esci]]** : la manière dont le navigateur forensique accède au réseau. Le proxy ne vaut que pour le navigateur forensique, pas pour le reste du PC.

- (1) L'onglet [[=Percorso di rete]].
- (2) **[[=Uscita]]** : [[=nessuno]] (directe), *HTTP*, *SOCKS5* ou *Tor*. Avec *Tor*, WebSnex utilise le service Tor déjà actif sur le PC (SOCKS5 sur 127.0.0.1:9050 sauf indication contraire) ou démarre le Tor téléchargé dans l'onglet [[=Componenti]] et l'arrête en fin de session.
- (3) [[=Host]] et (4) [[=Porta]] du proxy (ils peuvent rester vides pour Tor).
- (5) [[=SOCKS5: i nomi li risolve il proxy (nessuna fuga DNS)]] : avec un proxy SOCKS5, les noms des sites sont aussi résolus par le proxy, de sorte qu'aucune requête DNS ne quitte le PC.
- (6) [[=VPN in uso]] : texte libre (par exemple fournisseur et ville) noté dans le journal d'audit. WebSnex ne gère pas le VPN : il le consigne.
- (7) **DNS** : le serveur DNS. [[=sistema]] utilise celui du PC (en général la box) ; *Google*, *Cloudflare*, *Quad9* sont des serveurs publics ; [[=personalizzato]] utilise les adresses saisies en (8). Le serveur public vaut pour le relevé DNS du site et pour la copie des paquets ; sans copie des paquets, le navigateur utilise le DNS-over-HTTPS du même fournisseur. Avec un proxy qui résout les noms, c'est le proxy qui décide. Le serveur utilisé est consigné dans le journal d'audit. Dans l'exemple : *Google*.
- (8) [[=DNS personalizzato]] : une ou deux adresses IP, avec le choix [[=personalizzato]].

Cadre **[[=Fotografia della rete]]** : avant la navigation, WebSnex fixe dans le dossier l'état du réseau à cet instant.

- (9) [[=IP pubblico di uscita]] : l'IP avec laquelle le navigateur sort sur Internet, vue par le navigateur lui-même (donc derrière le même proxy ou VPN).
- (10) [[=Servizio IP]] : le service qui renvoie l'IP publique (par défaut `https://api.ipify.org`).
- (11) [[=Indirizzi IP del sito (DNS)]], (12) [[=Intestatario del dominio (whois)]], (13) [[=Strada fino al sito (traceroute)]] : les relevés sur le site de départ, enregistrés avec leur empreinte dans le dossier `network` de la session. DNS et traceroute partent du PC : avec un proxy actif, ils sont ignorés pour ne pas révéler l'IP réelle.

Cadre **[[=Traffico grezzo]]** :

- (14) [[=Copia dei pacchetti del browser forense in formato pcapng]] : en plus du journal HTTP, une copie des paquets du seul navigateur forensique (le trafic des autres programmes n'entre jamais dans le fichier). La capture est réalisée par pktmon, inclus dans Windows, et nécessite les droits d'administrateur : au démarrage de la session, Windows demande une confirmation. Désactivée dans l'exemple.
- (15) [[=Salva anche le chiavi TLS della sessione]] : avec la copie des paquets, les clés permettant de relire en clair le trafic chiffré avec Wireshark.

En dessous, une ligne indique si la capture de paquets est disponible sur ce PC.

### 3.4 Preuves

![Onglet Preuves]({IMG}/07_prove.png)

Cadre **[[=Che cosa si può fissare]]** : les boutons disponibles dans la fenêtre de session. Chaque fichier est scellé par son empreinte au moment où il est créé.

- (1) L'onglet [[=Prove]].
- (2) [[=Istantanea dell'area visibile (PNG)]] : la partie de la page visible dans la fenêtre du navigateur.
- (3) [[=Istantanea della pagina intera (PNG)]] : toute la page, de haut en bas.
- (4) [[=Sorgente della pagina così com'è nel browser (DOM)]] : le code HTML de la page tel que le navigateur l'a construit.
- (5) [[=Un'istantanea da sola a ogni pagina caricata]] : une capture automatique de chaque nouvelle page.

Cadre **[[=Registrazione continua]]** : ce qui est enregistré automatiquement pendant toute la session.

- (6) [[=Sorgente e impronta di ogni pagina caricata]].
- (7) [[=File scaricati nella cartella della sessione, con impronta]].
- (8) [[=Registro HTTP: ogni richiesta e risposta, con intestazioni e orari]] (`network/http-log.jsonl`).
- (9) [[=Archivio HAR 1.2, con i contenuti delle risposte]] : créée à la fermeture à partir du journal HTTP. **Désactivée** dans l'exemple.
- (10) [[=Filmato della sessione (finestra del browser)]] : filme uniquement la fenêtre du navigateur forensique, même si elle est recouverte par d'autres fenêtres. **Désactivé** dans l'exemple.
- (11) [[=Fotogrammi/s]] : images par seconde de la vidéo (de 1 à 30, 10-15 conseillées).

### 3.5 Scellés

![Onglet Scellés]({IMG}/08_sigilli.png)

- (1) L'onglet [[=Sigilli]].
- (2) SHA-256 est toujours calculé sur chaque preuve.
- (3) [[=Aggiungi SHA-1]] et (4) [[=Aggiungi MD5]] : empreintes supplémentaires pour les laboratoires qui les demandent encore (seules, elles ne suffisent plus).
- (5) [[=Registro di audit a catena di hash]] : chaque ligne du journal porte l'empreinte de la précédente ; supprimer ou modifier une ligne rompt la chaîne.
- (6) [[=Manifest con le impronte alla chiusura (manifest.json + .sha256)]] : à la fermeture de la session, la liste de tous ses fichiers avec leur empreinte. L'horodatage et la signature portent sur ce fichier.

### 3.6 Temps et signature

![Onglet Temps et signature]({IMG}/09_tempo_firma.png)

Cadre **[[=Ora certa]]** :

- (1) L'onglet [[=Tempo e firma]].
- (2) [[=Confronta l'ora del PC con NTP]] : à l'ouverture de chaque acquisition, l'horloge du PC est comparée à un serveur NTP et l'écart est consigné. Les heures sont toujours écrites en UTC et en heure locale.
- (3) [[=Server NTP]] (par défaut `pool.ntp.org`) et (4) le résultat de la dernière comparaison.

Cadre **[[=Marca temporale e firma]]** :

- (5) [[=Marca temporale RFC 3161 sul manifest]] : une TSA (autorité d'horodatage) atteste que le manifeste existait à cette heure. Le fichier `manifest.json.tsr` est créé et vérifié immédiatement. Seule l'empreinte du manifeste est envoyée à la TSA, depuis le PC et non par le proxy du navigateur.
- (6) [[=Servizio TSA]] : l'adresse de la TSA principale (par défaut `https://freetsa.org/tsr`).
- (7) [[=TSA di riserva]] : d'autres TSA, séparées par des espaces, essayées dans l'ordre si la principale ne répond pas. Si aucune ne répond, l'horodatage peut être demandé plus tard depuis la page [[=Casi]] ([[⏱  Marca temporale mancante]]) et il est retenté à la clôture du dossier.
- (8) [[=Firma del manifest (CMS / PKCS#7 staccata)]] : signe le manifeste avec le certificat de l'opérateur (`manifest.json.p7s`). **Désactivée** dans l'exemple : aucun certificat chargé.
- (9) [[=Certificato]] : le fichier .p12 / .pfx de l'opérateur. Le mot de passe est demandé à chaque session et n'est jamais enregistré.
- (10) [[Prova la TSA]] : demande un horodatage d'essai à chaque TSA indiquée et montre lesquelles répondent.
- (11) [[Prova il certificato…]] : ouvre le certificat avec son mot de passe et affiche titulaire, émetteur et date d'expiration.
- (12) Le résultat des essais. Dans l'exemple, toutes les TSA ont répondu (✔).

Si la signature est activée mais que le certificat ne s'ouvre pas au démarrage de la session, WebSnex propose de continuer **sans signature** : le choix est consigné et les rapports indiquent la session comme « non signée par choix de l'opérateur ».

### 3.7 Navigateur

![Onglet Navigateur]({IMG}/10_browser.png)

Cadre **[[=Motore Gecko]]** :

- (1) L'onglet [[=Browser]].
- (2) **firefox.exe** : le Firefox à utiliser. Vide = le Firefox ESR portable téléchargé dans l'onglet [[=Componenti]] ; à défaut, celui installé sur le PC.
- (3) Version, build et provenance du Firefox trouvé (vert = ESR).

Cadre **[[=Profilo isolato]]** : le navigateur forensique ne touche jamais votre propre Firefox. Il démarre avec un profil vide, sans historique, cookies, extensions, télémétrie ni mises à jour.

- (4) [[=Profilo]] : [[=usa e getta]] (supprimé à la fermeture) ou [[=conserva nel caso]] (si les cookies et le cache de la session sont nécessaires).
- (5) [[=Niente cache su disco]].
- (6) [[=Lingue]] : les langues préférées envoyées aux sites (en-tête Accept-Language).
- (7) [[=Larghezza]] et (8) [[=Altezza]] de la fenêtre du navigateur forensique, en pixels.

### 3.8 Composants

![Onglet Composants]({IMG}/11_componenti.png)

- (1) L'onglet [[=Componenti]].
- (2) **Firefox ESR portable** : version, dossier, date de téléchargement et empreinte SHA-512 du moteur du navigateur forensique. Il est téléchargé depuis Mozilla dans le dossier `tools`, comparé à l'empreinte publiée par Mozilla et extrait sans rien installer. Il reste à la version téléchargée.
- (3) [[Scarica / aggiorna]] télécharge ou met à jour le composant ; [[Rimuovi]] le supprime ; (4) [[Apri cartella tools]] ouvre le dossier des composants.
- (5) **pktmon** : la capture de paquets incluse dans Windows 10 (2004 et suivantes) et Windows 11. Aucun pilote à installer.
- (6) **Wireshark** (facultatif) : sert à relire les captures pcapng. Il est téléchargé, vérifié avec l'empreinte SHA-256 publiée et extrait dans `tools` sans installation.
- (7) **Tor · Expert Bundle** : nécessaire pour la sortie *Tor* si Tor n'est pas déjà actif sur le PC. Il est téléchargé depuis dist.torproject.org, vérifié et extrait dans `tools/tor`.

![Onglet Composants, partie basse]({IMG}/11b_componenti_basso.png)

En bas de l'onglet : l'état de Tor (1) avec ses boutons (2) et le rappel (3) **[[=Tutto in una cartella]]** : WebSnex n'installe rien dans le système et son dossier peut être copié sur un autre PC ou sur une clé USB.

### 3.9 Enregistrer la configuration

![Configuration enregistrée]({IMG}/12_salvata.png)

Appuyez sur (1) [[Salva configurazione]] : la barre du bas (2) confirme l'enregistrement.

## 4. Exemple complet : acquisition de www.bbc.com

Le parcours complet : nouveau dossier, session dans le navigateur forensique sur https://www.bbc.com/, capture de la page entière, fermeture et scellé de la session, contrôle, clôture et scellé du dossier, archivage.

### 4.1 Nouveau dossier

![Page Dossiers, encore vide]({IMG}/13_casi_vuoto.png)

Ouvrez la page [[☰  Casi]] depuis le menu de gauche et appuyez sur (1) [[＋  Nuovo caso]]. Le filtre (2) affiche tous les dossiers, seulement les ouverts, seulement les scellés ou les archives ; (3) indique le dossier utilisé.

WebSnex passe à la page [[=Caso corrente]] avec les champs vides.

![Données du dossier et de l'opérateur]({IMG}/14_caso_compilato.png)

Cadre **[[=Il caso]]** : ces données identifient le dossier, donnent son nom au répertoire et sont répétées dans le journal d'audit à chaque session. Après la première session, elles ne peuvent plus être modifiées. Les champs marqués * sont obligatoires.

- (1) [[=Numero]] * : numéro de procédure ou de dossier (dans l'exemple DEMO-001/2026).
- (2) [[=Oggetto]] * : de quoi il s'agit.
- (3) [[=Disposto da]] : autorité judiciaire ou commanditaire.
- (4) [[=Incarico]] : acte et date de la mission ou de la délégation.
- (5) [[=Parti]] : personnes concernées.
- (6) [[=Note]] : question posée, références.

Cadre **[[=Chi opera]]** : la personne assise devant le navigateur. Chaque ligne du journal porte son nom, avec le nom du PC et l'utilisateur Windows.

- (7) [[=Operatore]] * : prénom et nom.
- (8) [[=Qualifica]], (9) [[=Matricola]], (10) [[=Ente / studio]], (11) [[=Recapito]].

Appuyez ensuite sur (12) [[＋  Crea il caso con questi dati]]. Vous pouvez aussi appuyer directement sur (13) [[▶  Avvia nuova sessione nel browser]] : le dossier est créé avec les données saisies. (14) [[⎙  Report PDF del caso]] crée à tout moment le rapport PDF du dossier avec toutes ses sessions.

### 4.2 Le dossier est créé

![Dossier créé]({IMG}/15_caso_creato.png)

Le dossier devient le dossier en cours : son numéro apparaît dans la case (2) de l'en-tête et la barre du bas (3) confirme le répertoire créé. Le bouton (1) [[▶  Avvia nuova sessione nel browser]] clignote : c'est l'étape suivante.

### 4.3 Nouvelle session

![Fenêtre Nouvelle session]({IMG}/16_nuova_sessione.png)

En appuyant sur [[▶  Avvia nuova sessione nel browser]], WebSnex demande :

- (1) [[=Luogo]] * : où se déroule la session (dans l'exemple « Vérone (démo) »).
- (2) [[=Presenti]] : les autres personnes présentes (vide = personne).
- (3) [[=Indirizzo da aprire]] * : la page par laquelle démarre le navigateur forensique, ici `https://www.bbc.com/`. Seules les adresses http:// et https:// bien formées sont acceptées.

Tout est consigné dans le journal d'audit, le manifeste et le rapport. Appuyez sur (4) [[▶  Apri il browser]] (ou (5) [[=Annulla]]).

Si la signature du manifeste est activée, WebSnex demande alors le mot de passe du certificat. Si la copie des paquets est activée, Windows demande de confirmer les droits d'administrateur pour pktmon.

### 4.4 La fenêtre de session et le navigateur forensique

Avant d'ouvrir la page, WebSnex vérifie l'heure avec NTP, note l'IP publique de sortie et effectue les relevés sur le site (DNS, whois, traceroute). Deux fenêtres s'ouvrent ensuite : le navigateur forensique et, à côté, la fenêtre de contrôle de la session.

![La fenêtre de session]({IMG}/17_sessione_avviata.png)

En haut, le dossier en cours, bien visible, avec le lieu et l'opérateur. Puis :

- (1) L'état de la session : *[[=in corso]]*, fermeture, *[[=sigillata]]*.
- (2) [[=Prove fissate]], (3) [[=Richieste HTTP]], (4) [[=Durata]] : les compteurs de la session.
- (5) [[=Indirizzo]] et (6) [[Apri]] : ouvrent une autre adresse dans le navigateur forensique (aussi avec Entrée). On peut aussi naviguer directement dans le navigateur.
- (7) [[▣  Istantanea visibile]], (8) [[▤  Istantanea pagina intera]], (9) [[‹›  Sorgente della pagina]] : fixent la preuve correspondante de la page ouverte.
- (10) [[✎  Annotazione]] avec le texte écrit en (11) : une note de l'opérateur dans le journal d'audit (aussi avec Entrée).
- (12) [[▶  Acquisisci video della pagina]] : acquiert la vidéo présente dans la page (fichier original si possible, sinon un enregistrement).
- (13) [[■  Chiudi e sigilla la sessione]] et (14) [[Apri cartella]] (le répertoire de la session).
- (15) [[=Registro di audit]] : les opérations de la session au fur et à mesure. L'interrupteur [[=Sempre in primo piano]] garde la fenêtre au-dessus des autres.

![Le navigateur forensique sur www.bbc.com]({IMG}/18_browser_bbc.png)

Le navigateur forensique est un Firefox normal avec un profil isolé. À l'ouverture, le site affiche la demande de consentement aux cookies : l'opérateur décide comment répondre, comme le ferait n'importe quel utilisateur (dans l'exemple, le choix est « I do not agree »). Chaque page chargée est consignée avec sa source et son empreinte.

![La page prête pour l'acquisition]({IMG}/18b_browser_bbc_pronto.png)

### 4.5 Capture de la page entière

![Acquisition de la page entière en cours]({IMG}/19_pagina_intera_in_corso.png)

Appuyez sur (1) [[▤  Istantanea pagina intera]]. L'avertissement rouge (2) apparaît : la page défile toute seule jusqu'en bas et est recomposée en une seule image. N'utilisez pas le navigateur avant la fin. Avec les pages à défilement infini (réseaux sociaux), seul le contenu déjà chargé est acquis : faites d'abord défiler la page aussi loin que nécessaire.

![Capture fixée]({IMG}/20_pagina_intera_fatta.png)

À la fin, le compteur (1) augmente et le journal (2) indique le fichier `screenshots/…_pagina.png` avec son empreinte SHA-256.

### 4.6 Fermer et sceller la session

Appuyez sur [[■  Chiudi e sigilla la sessione]]. WebSnex ferme le navigateur, écrit le manifeste avec l'empreinte de chaque fichier de la session, demande l'horodatage (et la signature, si activée), vérifie tout et consigne la fermeture dans le journal.

![Session scellée]({IMG}/21_sessione_sigillata.png)

L'état (1) devient *[[=sigillata]]*. (2) [[⎙  Report PDF]] crée le rapport PDF du dossier, (3) [[Apri cartella]] ouvre le répertoire de la session ; le journal (4) affiche le résultat de l'horodatage et du scellé. La fenêtre de session peut maintenant être fermée.

### 4.7 Contrôler et consulter le dossier

![Le dossier dans la page Dossiers]({IMG}/22_casi_aperto.png)

Dans la page [[=Casi]], sélectionnez le dossier dans la liste (1) : à droite (2) ses détails. Les commandes :

- (3) [[＋  Nuovo caso]].
- (4) [[▶  Apri e continua il caso]] : le dossier devient le dossier en cours pour ajouter d'autres sessions.
- (5) [[◉  Consulta (sola lettura)]] : sessions, preuves et journaux du dossier, sans pouvoir les modifier.
- (6) [[Apri cartella]] : le répertoire du dossier.
- (7) [[⛓  Controlla i registri del caso]] : recalcule la chaîne du journal d'audit, les manifestes de chaque session et, s'il existe, le scellé.
- (8) [[Verifica il sigillo]] : pour un dossier scellé, recontrôle chaque fichier par rapport à `seal.json`.
- (9) [[⏱  Marca temporale mancante]] : demande l'horodatage des sessions fermées qui n'en ont pas eu (TSA injoignable à la fermeture).
- (10) [[▣  Archivia (zip + hash)…]] et (11) [[⇪  Esporta (zip + hash)…]] : pour les dossiers scellés (sections 4.9 et 6).
- (12) [[✕  Elimina il caso…]] : supprime définitivement un dossier ouvert ; la suppression reste consignée dans le registre des dossiers.
- (13) [[⛓  Chiudi e sigilla il caso…]].

![Journaux contrôlés]({IMG}/23_registri_controllati.png)

Après (1) [[⛓  Controlla i registri del caso]], la barre (2) affiche le résultat : verte si tout est intact. Un clic sur la barre ouvre le détail du contrôle.

![Consultation en lecture seule]({IMG}/24_consultazione.png)

[[◉  Consulta (sola lettura)]] ouvre le dossier dans une fenêtre séparée : (1) les sessions, les données du dossier et le journal d'audit ; (2) le contenu de l'élément choisi, avec heure, type et fichier ; (3) les données du fichier choisi (chemin, taille, empreinte notée, événement du journal) et, en dessous, l'aperçu avec le résultat de la vérification de l'empreinte. (4) [[Apri una copia con il programma predefinito]] ouvre une copie du fichier (l'original n'est jamais modifié) ; (5) [[⛓  Controlla il registro]] recalcule la chaîne du journal d'audit.

### 4.8 Clôturer et sceller le dossier

Lorsque les acquisitions sont terminées, sélectionnez le dossier et appuyez sur [[⛓  Chiudi e sigilla il caso…]].

![Confirmation du scellé]({IMG}/25_conferma_sigillo.png)

La fenêtre de confirmation explique ce qui se passe : WebSnex vérifie le journal d'audit et les empreintes de toutes les sessions, crée dans le dossier `reports` les rapports PDF définitifs (un pour le dossier et un par session), écrit `seal.json` avec l'empreinte de chaque fichier et consigne le scellé dans le journal. Les fichiers passent ensuite en lecture seule et le dossier n'accepte plus de sessions. Appuyez sur (1) [[=Sigilla il caso]] (ou (2) [[=Annulla]] pour annuler).

Avec l'horodatage activé (onglet [[=Tempo e firma]]), WebSnex demande aussi un horodatage RFC 3161 sur `seal.json` (`seal.json.tsr`) : la date du scellé, et avec elle les rapports, le journal d'audit et l'empreinte de chaque fichier, est certifiée par la TSA et se vérifie même sans réseau. Si aucune TSA ne répond, le dossier est scellé quand même et le journal le consigne.

![Dossier scellé]({IMG}/26_caso_sigillato.png)

Le dossier apparaît comme [[=■ SIGILLATO]] dans la liste (1), avec ses détails (2). Les boutons (3) [[Verifica il sigillo]] et (4) [[▣  Archivia (zip + hash)…]] sont maintenant actifs ; la ligne d'état (5) indique l'empreinte de `seal.json` et le dossier des rapports.

![Vérification du scellé]({IMG}/27_verifica_sigillo.png)

[[Verifica il sigillo]] recontrôle chaque fichier du dossier par rapport à `seal.json` et affiche le résultat.

### 4.9 Archiver le dossier

Sélectionnez le dossier scellé et appuyez sur [[▣  Archivia (zip + hash)…]].

![Confirmation de l'archivage]({IMG}/28_conferma_archivio.png)

Le dossier est vérifié (scellé et empreintes), compressé dans un zip, relu fichier par fichier par rapport à `seal.json` et déplacé dans les archives des dossiers (`cases\_archivio`) avec son empreinte SHA-256 et une fiche des informations de base. Appuyez sur (1) [[=Archivia]].

![Dossier archivé]({IMG}/29_archiviato.png)

La ligne d'état (1) indique le zip créé et son empreinte. Le dossier disparaît de la liste des dossiers ouverts et scellés.

![Le filtre Archives]({IMG}/30_archivio.png)

Avec le filtre (1) [[=Archivio]], la liste (2) affiche les dossiers archivés et (3) leurs détails. De là : (4) [[◉  Consulta (sola lettura)]] ouvre une copie extraite du zip vérifié, (5) [[Verifica lo zip]] recontrôle l'archive, (6) [[⇪  Esporta (zip + hash)…]] copie le zip dans un dossier de votre choix (par exemple un support à remettre) avec son empreinte et une attestation PDF.

L'acquisition de démonstration est terminée.

## 5. Contenu du dossier

```
cases\
  DEMO-001-2026\                    le dossier
    case.json                       données du dossier
    audit.jsonl                     journal d'audit chaîné par hachage
    20261213-191521\                une session (date et heure d'ouverture)
      screenshots\                  captures (…_visibile.png, …_pagina.png)
      html\                         sources des pages (DOM)
      network\                      journal HTTP, DNS, whois, traceroute (pcapng et HAR si activés)
      downloads\                    fichiers téléchargés
      video\                        vidéo de la session, si activée
      manifest.json                 empreintes de tous les fichiers de la session
      manifest.json.sha256
      manifest.json.tsr             horodatage RFC 3161
      manifest.json.p7s             signature de l'opérateur, si activée
      tool-actions.jsonl            actions de WebSnex dans le navigateur (commandes, scripts, heures)
    reports\                        rapports PDF définitifs (dossier et sessions), avec .sha256
    seal.json, .sha256, .tsr        scellé du dossier
  _archivio\DEMO-001-2026\          après l'archivage : zip, empreinte et fiche
  _registro-casi.jsonl              registre des suppressions, archivages, exportations
```

Chaque ligne de `audit.jsonl` contient l'heure UTC et locale, la session, l'opérateur, le nom du PC, l'utilisateur Windows, une description lisible de l'opération et l'empreinte de la ligne précédente. Les rapports PDF reprennent les données du dossier, l'opérateur, la configuration utilisée, les relevés réseau, la liste des preuves avec leurs empreintes, le journal d'audit complet et le résultat de l'horodatage et de la signature.

Le schéma résume la protection des preuves, de l'acquisition à la vérification par le destinataire du dossier :

![Comment WebSnex protège les preuves]({IMG}/31_schema_protezione.png)

## 6. Ce que WebSnex fait sur la page cible

Une preuve web tient si l'on peut distinguer ce qui était sur le site de ce qu'a fait l'outil. WebSnex le documente de trois façons : cette section énumère tout ce qu'il fait ; chaque session contient `tool-actions.jsonl`, avec chaque commande envoyée au navigateur (heure à la milliseconde, onglet, action, empreinte SHA-256 et texte complet de chaque script exécuté dans la page) ; dans le HAR, chaque requête indique son origine. Le fichier entre dans le manifeste de la session, il est donc signé et horodaté avec les autres preuves, et le rapport de session le résume dans le chapitre « Empreinte de l'outil ».

**Sur la page visitée**

| Action | Quand | Effet sur la page |
|---|---|---|
| Lecture de l'adresse, du titre et de l'onglet au premier plan | à chaque capture et à chaque chargement de page | aucun : lit `location.href`, `document.title`, `document.visibilityState`, `document.hasFocus()` |
| Source de la page | sur demande et, si activé, à chaque chargement de page | aucun : lit le DOM (`outerHTML`) |
| Capture de la zone visible | sur demande et, si activé, à chaque chargement de page | aucun : l'image est produite par le navigateur, sans script dans la page |
| Capture de la page entière | sur demande | **temporaire**, voir ci-dessous |
| Ouverture d'une adresse | adresse de départ ou adresse saisie dans la fenêtre de session | navigation, comme une adresse saisie par l'utilisateur |
| Capture vidéo | sur demande | **temporaire**, voir ci-dessous |

*Page entière.* La page défile du haut jusqu'à la fin du contenu déjà chargé, un écran à la fois, avec 600 ms d'attente et jusqu'à 2,5 s pour les images visibles. Les éléments « sticky » deviennent statiques et les éléments « fixed » (barres, chats, bannières) sont masqués à partir du deuxième écran, avec des styles en ligne. À la fin, les styles et la position de défilement sont rétablis ; le nombre d'éléments touchés figure dans le journal d'audit et dans le rapport. Le défilement peut amener le site à charger d'autres contenus (images chargées quand elles deviennent visibles, défilement infini) : ce sont de vraies requêtes du site, provoquées par le défilement, et dans le HAR elles portent `during_tool_action`.

*Vidéo.* WebSnex dessine des cadres numérotés sur les vidéos pour que l'opérateur choisisse laquelle capturer, puis les retire ; il recharge la page, ramène la vidéo au début, active le son et la lance. L'enregistrement (MediaRecorder) s'exécute dans un monde JavaScript séparé (sandbox), que les scripts de la page ne voient pas. Si le fichier original est accessible, il est téléchargé hors du navigateur, par le même chemin réseau et avec les cookies de la session.

WebSnex ne clique pas, ne remplit pas de formulaires et n'accepte pas de bannières : c'est l'opérateur qui le fait dans le navigateur, comme un utilisateur.

**Ce que le site peut remarquer.** Le navigateur forensique est Firefox ESR avec un profil neuf : aucun historique, aucun cookie antérieur, cache désactivé si choisi, langues préférées et taille de fenêtre issues de la configuration. Firefox piloté par WebDriver expose `navigator.webdriver = true`, comme l'exige la norme W3C : un site peut donc savoir que le navigateur est automatisé. WebSnex ne le cache pas, car il faudrait pour cela modifier le navigateur.

**Dans le HAR**, chaque entrée porte `_websnex.origin` :

- `page` : requête de la page visitée ;
- `websnex` : onglet de service de WebSnex pour le contrôle de l'IP publique (ouvert en arrière-plan puis fermé, non rattaché aux pages du HAR) ;
- `browser` : requête de Firefox non liée à un onglet.

En outre, `initiated_by` signale les navigations demandées via WebSnex (adresse de l'opérateur, rechargement pour la vidéo) et `during_tool_action` les requêtes lancées pendant qu'une action de WebSnex modifiait la page.

**Hors du navigateur** (pas dans le HAR ; consignées dans `tool-actions.jsonl` et dans le journal d'audit) :

- NTP vers le serveur choisi, pour le contrôle de l'heure (aussi au démarrage du programme) ;
- DNS, whois et traceroute du site de départ, si activés (whois passe par Tor quand Tor est utilisé) ;
- contrôle de la sortie Tor avec check.torproject.org ;
- horodatage RFC 3161 : seule l'empreinte du manifeste ou du sceau est envoyée à la TSA, aucun contenu ;
- téléchargement du fichier vidéo original, lors d'une capture vidéo.

Les composants (Firefox ESR, Tor, Wireshark) ne sont téléchargés que si l'opérateur le demande dans l'onglet [[=Componenti]].

## 7. Bonnes pratiques et problèmes fréquents

- **Firefox ESR** : pour des acquisitions reproductibles, téléchargez Firefox ESR dans l'onglet [[=Componenti]] : la version reste fixe et est consignée dans le journal.
- **Heure du PC** : si le voyant *[[=ORA]]* est jaune ou rouge, corrigez l'horloge de Windows avant d'acquérir.
- **Bannières et demandes de connexion** : répondez dans le navigateur forensique comme le ferait un utilisateur ; les choix effectués restent dans le journal HTTP et dans les sources.
- **Pages à défilement infini** : avant la capture de la page entière, faites défiler la page aussi loin que nécessaire.
- **TSA injoignable** : la session se ferme quand même ; demandez l'horodatage plus tard avec [[⏱  Marca temporale mancante]].
- **Langue** : elle ne se change qu'avec le navigateur forensique fermé.
- **Exportation** : pour remettre un dossier, utilisez [[⇪  Esporta (zip + hash)…]] : le zip est accompagné de son empreinte et d'une attestation PDF.
- **Vérification d'un dossier reçu** : le destinataire ouvre l'onglet [[=Casi]], appuie sur [[🛡  Verifica un caso ricevuto…]] et choisit le zip (avec son `.sha256` et l'attestation PDF à côté). Sans réseau, WebSnex recontrôle l'empreinte du zip et la compare à l'attestation, puis `seal.json`, la chaîne du journal d'audit, l'empreinte de chaque fichier, les manifestes des sessions avec signature et horodatage RFC 3161, et rattache les certificats aux racines de confiance de Windows ou au dossier `trust` à côté du programme (où l'on peut ajouter, par exemple, la racine de la TSA). Le résultat est vert ou rouge, avec les détails ; la révocation des certificats (CRL/OCSP) ne peut pas être contrôlée sans réseau.
- **Portabilité** : copiez tout le dossier du programme ; les dossiers suivent l'emplacement indiqué dans [[=Destinazione]].
