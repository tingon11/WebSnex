# Manual de WebSnex

WebSnex adquiere páginas web con fines probatorios. Abre un navegador forense aislado (Firefox ESR controlado mediante WebDriver BiDi), fija las pruebas que elige el operador (capturas, código fuente de las páginas, registro de red, archivos descargados), anota cada operación en un registro de auditoría encadenado por hash y cierra cada sesión con un manifiesto de huellas, un sello de tiempo cualificado y, si se desea, la firma del operador. Los casos se cierran con un precinto y los informes PDF definitivos, y se archivan en un zip verificado.

Este manual describe cada pantalla y cada ajuste y después sigue paso a paso una adquisición completa del sitio https://www.bbc.com/.

> Las imágenes muestran un **caso de demostración** (DEMO-001/2026, «Operador Demo», carpeta `C:\WebSnex-Demo`): los datos son ficticios y solo sirven de ejemplo. Los números rojos de las imágenes corresponden a los números entre paréntesis del texto, por ejemplo (3).

## Índice

1. [Primer inicio: idioma y aviso](#1-primer-inicio-idioma-y-aviso)
2. [La ventana principal](#2-la-ventana-principal)
3. [La configuración](#3-la-configuración)
4. [Ejemplo completo: adquisición de www.bbc.com](#4-ejemplo-completo-adquisición-de-wwwbbccom)
5. [Qué contiene la carpeta del caso](#5-qué-contiene-la-carpeta-del-caso)
6. [Qué hace WebSnex en la página](#6-qué-hace-websnex-en-la-página)
7. [Buenas prácticas y problemas frecuentes](#7-buenas-prácticas-y-problemas-frecuentes)

## 1. Primer inicio: idioma y aviso

WebSnex es portátil: no se instala. Ejecute `WebSnex.exe` (o, desde el código fuente, `python gui.py`) desde su carpeta, incluso desde una memoria USB. Configuración, componentes descargados, archivos temporales y casos permanecen en la carpeta del programa.

En el primer inicio, WebSnex pregunta el idioma. La elección vale para la interfaz y para los informes PDF y puede cambiarse en cualquier momento en la pestaña General de la configuración.

![Elección del idioma en el primer inicio](../img/es/01_lingua.png)

A continuación aparece el aviso en el idioma elegido. Léalo hasta el final: con «Acepto» (1) el programa se inicia y la versión aceptada queda anotada en `config.json`; con «Rechazo» (2) el programa se cierra. Si el texto cambia en una versión futura, se le volverá a preguntar. El texto puede consultarse de nuevo con el botón «Aviso legal» de la pestaña General.

![Aviso](../img/es/02_disclaimer.png)

## 2. La ventana principal

![La ventana principal](../img/es/03_principale.png)

La ventana principal tiene tres partes: la columna de mandos a la izquierda, el área de trabajo en el centro y una barra de estado abajo.

**Trabajo** (arriba a la izquierda):

- (1) «Casos»: la lista de casos, con los mandos para abrirlos, consultarlos, comprobarlos, precintarlos, archivarlos y exportarlos.
- (2) «Caso actual»: los datos del caso en curso y el inicio de una nueva sesión en el navegador forense.
- (3) «Configuración»: las pestañas de ajustes (capítulo 3).

**Herramientas**:

- (4) «Guardar configuración»: escribe los ajustes en `config.json`. También se guardan al iniciar cada sesión y al cerrar el programa.
- (5) «Abrir la carpeta de casos»: abre la carpeta de los casos en el Explorador de archivos.
- (6) «Manual»: abre este manual en una ventana, con el índice de capítulos y la búsqueda (Ctrl+F).

**Comprobaciones**:

- (7) «Comparar la hora con NTP»: compara el reloj del PC con el servidor NTP indicado en la pestaña Hora y firma y muestra la diferencia.
- (8) «Actualizar el estado de los componentes»: vuelve a buscar Firefox y los demás componentes (útil después de una descarga).

**Estado** (9): cinco indicadores muestran si todo está listo. *GECKO* es la versión de Firefox encontrada, *CANAL* su canal de distribución (se recomienda ESR para adquisiciones reproducibles), *RED* la salida de red del navegador forense, *HORA* la diferencia del reloj respecto a NTP, *DISCO* indica si la carpeta de los casos es escribible. Verde = correcto, amarillo = revisar, rojo = corregir.

En la cabecera, la casilla (10) muestra el número del caso en curso y, a la derecha, (11) el estado del navegador forense (detenido, iniciándose, adquisición en curso, cerrándose). La barra inferior (12) indica el resultado de la última operación; a la derecha aparecen el sistema operativo y los datos de contacto del autor.

Las pestañas de configuración y el caso en curso muestran además cinco recuadros de resumen: caso, operador, motor (versión de Firefox), salida de red y reloj. Lo que aún falta aparece en amarillo.

## 3. La configuración

Pulse (3) «Configuración» y elija una pestaña. A continuación se describe cada pestaña con todos sus elementos. El ejemplo de este manual usa: logotipo y cabecera de la organización, firma del manifiesto **desactivada** (sin certificado cargado), archivo HAR y vídeo **desactivados**, todo lo demás con los valores predeterminados.

### 3.1 General

![Pestaña General](../img/es/04_generale.png)

Recuadro **Encabezado de los informes**: el logotipo y tres líneas de la empresa, organismo o unidad del operador. Aparecen en grande en la portada de los informes PDF y en pequeño en la cabecera de cada página.

- (1) La pestaña General.
- (2) Logotipo: la ruta del logotipo. Se elige con (3) «Examinar…» (PNG o JPG; se recomienda fondo transparente). El archivo se copia en la carpeta `branding` del programa y su huella se anota en el informe. En el ejemplo es el logotipo de OSInt Info.
- (4) La vista previa del logotipo elegido.
- (5) Línea 1, (6) Línea 2, (7) Línea 3: las líneas de la cabecera, por ejemplo organismo, unidad y sede. En el ejemplo la línea 1 es «OSInt Info» y las demás quedan vacías.
- (8) «Quitar el logotipo»: quita el logotipo de los informes.

Recuadro **Los casos**: un recordatorio de cómo funcionan los casos (permanecen abiertos hasta que usted los cierra y precinta desde la página Casos).

Recuadro **Idioma**:

- (9) El idioma de la interfaz y de los informes PDF. El cambio se aplica de inmediato (la ventana se reconstruye en el nuevo idioma); los informes ya creados conservan su idioma. Durante una sesión de adquisición no se puede cambiar el idioma.
- (10) «Aviso legal»: vuelve a mostrar el aviso aceptado en el primer inicio.

### 3.2 Destino

![Pestaña Destino](../img/es/05_destinazione.png)

- (1) La pestaña Destino.
- (2) Carpeta: dónde se crean los casos. Cada caso tiene su propia carpeta con el registro de auditoría (`audit.jsonl`); dentro, cada sesión tiene una carpeta con fecha y hora que nunca se reutiliza. Vacío = la carpeta `cases` junto al programa.
- (3) «Examinar…»: elige otra ubicación (por ejemplo un disco externo dedicado a las pruebas).

### 3.3 Ruta de red

![Pestaña Ruta de red](../img/es/06_rete.png)

Recuadro **Por dónde sale**: cómo sale a la red el navegador forense. El proxy vale solo para el navegador forense, no para el resto del PC.

- (1) La pestaña Ruta de red.
- (2) **Salida**: ninguno (directa), *HTTP*, *SOCKS5* o *Tor*. Con *Tor*, WebSnex usa el servicio Tor que ya esté activo en el PC (SOCKS5 en 127.0.0.1:9050 si no se indica otro) o inicia el Tor descargado en la pestaña Componentes y lo detiene al final de la sesión.
- (3) Host y (4) Puerto del proxy (pueden quedar vacíos con Tor).
- (5) SOCKS5: los nombres los resuelve el proxy (sin fuga DNS): con un proxy SOCKS5, también los nombres de los sitios los resuelve el proxy, de modo que ninguna consulta DNS sale del PC.
- (6) VPN en uso: texto libre (por ejemplo proveedor y ciudad) que se anota en el registro de auditoría. WebSnex no gestiona la VPN: la deja constancia.
- (7) **DNS**: el servidor DNS. sistema usa el del PC (normalmente el router); *Google*, *Cloudflare*, *Quad9* son servidores públicos; personalizado usa las direcciones escritas en (8). El servidor público vale para el registro DNS del sitio y para la copia de los paquetes; sin copia de paquetes, el navegador usa el DNS-over-HTTPS del mismo proveedor. Con un proxy que resuelve los nombres, decide el proxy. El servidor utilizado se anota en el registro de auditoría. En el ejemplo: *Google*.
- (8) DNS personalizado: una o dos direcciones IP, con la opción personalizado.

Recuadro **Fotografía de la red**: antes de navegar, WebSnex fija en el caso el estado de la red en ese momento.

- (9) IP pública de salida: la IP con la que el navegador sale a Internet, vista por el propio navegador (por tanto detrás del mismo proxy o VPN).
- (10) Servicio IP: el servicio que devuelve la IP pública (por defecto `https://api.ipify.org`).
- (11) Direcciones IP del sitio (DNS), (12) Titular del dominio (whois), (13) Ruta hasta el sitio (traceroute): los registros sobre el sitio de inicio, guardados con su huella en la carpeta `network` de la sesión. DNS y traceroute parten del PC: con un proxy activo se omiten para no revelar la IP real.

Recuadro **Tráfico en bruto**:

- (14) Copia de los paquetes del navegador forense en formato pcapng: además del registro HTTP, una copia de los paquetes solo del navegador forense (el tráfico de otros programas nunca entra en el archivo). La captura la realiza pktmon, incluido en Windows, y requiere derechos de administrador: al iniciar la sesión Windows pide confirmación. Desactivada en el ejemplo.
- (15) Guardar también las claves TLS de la sesión: junto con la copia de paquetes, las claves para leer en claro el tráfico cifrado con Wireshark.

Debajo, una línea indica si la captura de paquetes está disponible en este PC.

### 3.4 Pruebas

![Pestaña Pruebas](../img/es/07_prove.png)

Recuadro **Qué se puede fijar**: los botones disponibles en la ventana de sesión. Cada archivo se precinta con su huella en el momento en que se crea.

- (1) La pestaña Pruebas.
- (2) Captura del área visible (PNG): la parte de la página visible en la ventana del navegador.
- (3) Captura de la página completa (PNG): toda la página, de arriba abajo.
- (4) Código fuente de la página tal como está en el navegador (DOM): el código HTML de la página tal como lo ha construido el navegador.
- (5) Una captura automática en cada página cargada: una captura automática de cada página nueva.

Recuadro **Registro continuo**: lo que se registra automáticamente durante toda la sesión.

- (6) Código fuente y huella de cada página cargada.
- (7) Archivos descargados en la carpeta de la sesión, con huella.
- (8) Registro HTTP: cada petición y respuesta, con cabeceras y horas (`network/http-log.jsonl`).
- (9) Archivo HAR 1.2, con los contenidos de las respuestas: se crea al cerrar a partir del registro HTTP. **Desactivado** en el ejemplo.
- (10) Vídeo de la sesión (ventana del navegador): graba solo la ventana del navegador forense, aunque esté tapada por otras ventanas. **Desactivado** en el ejemplo.
- (11) Fotogramas/s: fotogramas por segundo del vídeo (de 1 a 30, se recomiendan 10-15).

### 3.5 Precintos

![Pestaña Precintos](../img/es/08_sigilli.png)

- (1) La pestaña Sellos.
- (2) SHA-256 se calcula siempre sobre cada prueba.
- (3) Añadir SHA-1 y (4) Añadir MD5: huellas adicionales para los laboratorios que todavía las piden (por sí solas ya no bastan).
- (5) Registro de auditoría encadenado con hash: cada línea del registro lleva la huella de la anterior; borrar o modificar una línea rompe la cadena.
- (6) Manifiesto con las huellas al cerrar (manifest.json + .sha256): al cerrar la sesión, la lista de todos sus archivos con su huella. El sello de tiempo y la firma se aplican a este archivo.

### 3.6 Tiempo y firma

![Pestaña Tiempo y firma](../img/es/09_tempo_firma.png)

Recuadro **Hora cierta**:

- (1) La pestaña Hora y firma.
- (2) Comparar la hora del PC con NTP: al abrir cada adquisición, el reloj del PC se compara con un servidor NTP y la diferencia se anota. Las horas se escriben siempre en UTC y en hora local.
- (3) Servidor NTP (por defecto `pool.ntp.org`) y (4) el resultado de la última comparación.

Recuadro **Sello de tiempo y firma**:

- (5) Sello de tiempo RFC 3161 en el manifiesto: una TSA (autoridad de sellado de tiempo) certifica que el manifiesto existía a esa hora. Se crea el archivo `manifest.json.tsr` y se verifica en el acto. A la TSA solo se envía la huella del manifiesto, desde el PC y no a través del proxy del navegador.
- (6) Servicio TSA: la dirección de la TSA principal (por defecto `https://freetsa.org/tsr`).
- (7) TSA de reserva: otras TSA, separadas por espacios, que se prueban en orden si la principal no responde. Si ninguna responde, el sello puede pedirse más tarde desde la página Casos («Sello de tiempo pendiente») y se reintenta al cerrar el caso.
- (8) Firma del manifiesto (CMS / PKCS#7 separada): firma el manifiesto con el certificado del operador (`manifest.json.p7s`). **Desactivada** en el ejemplo: no se ha cargado ningún certificado.
- (9) Certificado: el archivo .p12 / .pfx del operador. La contraseña se pide en cada sesión y nunca se guarda.
- (10) «Probar la TSA»: pide un sello de prueba a cada TSA indicada y muestra cuáles responden.
- (11) «Probar el certificado…»: abre el certificado con su contraseña y muestra titular, emisor y caducidad.
- (12) El resultado de las pruebas. En el ejemplo, todas las TSA han respondido (✔).

Si la firma está activada pero el certificado no se abre al iniciar la sesión, WebSnex ofrece continuar **sin firma**: la elección se anota y los informes indican la sesión como «no firmada por decisión del operador».

### 3.7 Navegador

![Pestaña Navegador](../img/es/10_browser.png)

Recuadro **Motor Gecko**:

- (1) La pestaña Navegador.
- (2) **firefox.exe**: el Firefox que se usará. Vacío = el Firefox ESR portátil descargado en la pestaña Componentes; en su defecto, el instalado en el PC.
- (3) Versión, compilación y procedencia del Firefox encontrado (verde = ESR).

Recuadro **Perfil aislado**: el navegador forense nunca toca su Firefox personal. Se inicia con un perfil vacío, sin historial, cookies, extensiones, telemetría ni actualizaciones.

- (4) Perfil: desechable (se borra al cerrar) o conservar en el caso (si se necesitan las cookies y la caché de la sesión).
- (5) Sin caché en disco.
- (6) Idiomas: los idiomas preferidos que se envían a los sitios (cabecera Accept-Language).
- (7) Ancho y (8) Alto de la ventana del navegador forense, en píxeles.

### 3.8 Componentes

![Pestaña Componentes](../img/es/11_componenti.png)

- (1) La pestaña Componentes.
- (2) **Firefox ESR portátil**: versión, carpeta, fecha de descarga y huella SHA-512 del motor del navegador forense. Se descarga de Mozilla en la carpeta `tools`, se compara con la huella publicada por Mozilla y se extrae sin instalar nada. Permanece en la versión descargada.
- (3) «Descargar / actualizar» descarga o actualiza el componente; «Eliminar» lo elimina; (4) «Abrir la carpeta tools» abre la carpeta de los componentes.
- (5) **pktmon**: la captura de paquetes incluida en Windows 10 (2004 y posteriores) y Windows 11. No hay controladores que instalar.
- (6) **Wireshark** (opcional): sirve para leer las capturas pcapng. Se descarga, se verifica con la huella SHA-256 publicada y se extrae en `tools` sin instalación.
- (7) **Tor · Expert Bundle**: necesario para la salida *Tor* si Tor no está ya activo en el PC. Se descarga de dist.torproject.org, se verifica y se extrae en `tools/tor`.

![Pestaña Componentes, parte inferior](../img/es/11b_componenti_basso.png)

Al final de la pestaña: el estado de Tor (1) con sus botones (2) y el recordatorio (3) **Todo en una carpeta**: WebSnex no instala nada en el sistema y su carpeta puede copiarse a otro PC o a una memoria USB.

### 3.9 Guardar la configuración

![Configuración guardada](../img/es/12_salvata.png)

Pulse (1) «Guardar configuración»: la barra inferior (2) confirma que se ha guardado.

## 4. Ejemplo completo: adquisición de www.bbc.com

El recorrido completo: caso nuevo, sesión en el navegador forense sobre https://www.bbc.com/, captura de la página entera, cierre y precinto de la sesión, comprobación, cierre y precinto del caso, archivo.

### 4.1 Caso nuevo

![Página Casos, todavía vacía](../img/es/13_casi_vuoto.png)

Abra la página «Casos» desde el menú de la izquierda y pulse (1) «Caso nuevo». El filtro (2) muestra todos los casos, solo los abiertos, solo los precintados o el archivo; (3) indica la carpeta en uso.

WebSnex pasa a la página Caso actual con los campos vacíos.

![Datos del caso y del operador](../img/es/14_caso_compilato.png)

Recuadro **El caso**: estos datos identifican el caso, dan nombre a su carpeta y se repiten en el registro de auditoría en cada sesión. Tras la primera sesión ya no pueden modificarse. Los campos marcados con * son obligatorios.

- (1) Número *: número de procedimiento o de expediente (en el ejemplo DEMO-001/2026).
- (2) Asunto *: de qué se trata.
- (3) Dispuesto por: autoridad judicial o cliente.
- (4) Encargo: acto y fecha del encargo o de la delegación.
- (5) Partes: personas implicadas.
- (6) Notas: cuestión planteada, referencias.

Recuadro **Quién opera**: la persona sentada ante el navegador. Cada línea del registro lleva su nombre, junto con el nombre del PC y el usuario de Windows.

- (7) Operador *: nombre y apellidos.
- (8) Cargo, (9) Número de identificación, (10) Organismo / despacho, (11) Contacto.

Después pulse (12) «Crear el caso con estos datos». También puede pulsar directamente (13) «Iniciar una nueva sesión en el navegador»: el caso se crea con los datos introducidos. (14) «Informe PDF del caso» crea en cualquier momento el informe PDF del caso con todas sus sesiones.

### 4.2 El caso está creado

![Caso creado](../img/es/15_caso_creato.png)

El caso pasa a ser el caso en curso: su número aparece en la casilla (2) de la cabecera y la barra inferior (3) confirma la carpeta creada. El botón (1) «Iniciar una nueva sesión en el navegador» parpadea: es el siguiente paso.

### 4.3 Nueva sesión

![Ventana Nueva sesión](../img/es/16_nuova_sessione.png)

Al pulsar «Iniciar una nueva sesión en el navegador», WebSnex pregunta:

- (1) Lugar *: dónde se realiza la sesión (en el ejemplo «Verona (demo)»).
- (2) Presentes: otras personas presentes (vacío = nadie).
- (3) Dirección que abrir *: la página con la que se inicia el navegador forense, aquí `https://www.bbc.com/`. Solo se aceptan direcciones http:// y https:// bien formadas.

Todo queda anotado en el registro de auditoría, en el manifiesto y en el informe. Pulse (4) «Abrir el navegador» (o (5) Cancelar).

Si la firma del manifiesto está activada, WebSnex pide ahora la contraseña del certificado. Si la copia de paquetes está activada, Windows pide confirmar los derechos de administrador para pktmon.

### 4.4 La ventana de sesión y el navegador forense

Antes de abrir la página, WebSnex comprueba la hora con NTP, anota la IP pública de salida y realiza los registros sobre el sitio (DNS, whois, traceroute). Después se abren dos ventanas: el navegador forense y, a su lado, la ventana de control de la sesión.

![La ventana de sesión](../img/es/17_sessione_avviata.png)

Arriba, el caso en curso bien visible, con el lugar y el operador. Después:

- (1) El estado de la sesión: *en curso*, cerrándose, *sellada*.
- (2) Pruebas fijadas, (3) Peticiones HTTP, (4) Duración: los contadores de la sesión.
- (5) Dirección y (6) «Abrir»: abren otra dirección en el navegador forense (también con Intro). También se puede navegar directamente en el navegador.
- (7) «Captura de lo visible», (8) «Captura de página entera», (9) «Código fuente de la página»: fijan la prueba correspondiente de la página abierta.
- (10) «Anotación» con el texto escrito en (11): una nota del operador en el registro de auditoría (también con Intro).
- (12) «Adquirir el vídeo de la página»: adquiere el vídeo presente en la página (el archivo original si es posible, si no una grabación).
- (13) «Cerrar y sellar la sesión» y (14) «Abrir carpeta» (la carpeta de la sesión).
- (15) Registro de auditoría: las operaciones de la sesión a medida que ocurren. El interruptor Siempre en primer plano mantiene la ventana por encima de las demás.

![El navegador forense en www.bbc.com](../img/es/18_browser_bbc.png)

El navegador forense es un Firefox normal con un perfil aislado. Al abrirse, el sitio muestra la solicitud de consentimiento de cookies: el operador decide cómo responder, como haría cualquier usuario (en el ejemplo se elige «I do not agree»). Cada página cargada se anota con su código fuente y su huella.

![La página lista para la adquisición](../img/es/18b_browser_bbc_pronto.png)

### 4.5 Captura de la página entera

![Adquisición de la página entera en curso](../img/es/19_pagina_intera_in_corso.png)

Pulse (1) «Captura de página entera». Aparece el aviso rojo (2): la página se desplaza sola hasta el final y se recompone en una sola imagen. No use el navegador hasta que termine. En las páginas con desplazamiento infinito (redes sociales) solo se adquiere el contenido ya cargado: desplace antes la página tanto como sea necesario.

![Captura fijada](../img/es/20_pagina_intera_fatta.png)

Al terminar, el contador (1) aumenta y el registro (2) indica el archivo `screenshots/…_pagina.png` con su huella SHA-256.

### 4.6 Cerrar y precintar la sesión

Pulse «Cerrar y sellar la sesión». WebSnex cierra el navegador, escribe el manifiesto con la huella de cada archivo de la sesión, pide el sello de tiempo (y la firma, si está activada), lo verifica todo y anota el cierre en el registro.

![Sesión precintada](../img/es/21_sessione_sigillata.png)

El estado (1) pasa a *sellada*. (2) «Informe PDF» crea el informe PDF del caso, (3) «Abrir carpeta» abre la carpeta de la sesión; el registro (4) muestra el resultado del sello de tiempo y del precinto. Ahora puede cerrarse la ventana de sesión.

### 4.7 Comprobar y consultar el caso

![El caso en la página Casos](../img/es/22_casi_aperto.png)

En la página Casos, seleccione el caso en la lista (1): a la derecha (2) sus detalles. Los mandos:

- (3) «Caso nuevo».
- (4) «Abrir y continuar el caso»: el caso pasa a ser el caso en curso para añadir más sesiones.
- (5) «Consultar (solo lectura)»: sesiones, pruebas y registros del caso, sin poder modificarlos.
- (6) «Abrir carpeta»: la carpeta del caso.
- (7) «Comprobar los registros del caso»: recalcula la cadena del registro de auditoría, los manifiestos de cada sesión y, si existe, el precinto.
- (8) «Verificar el sello»: en un caso precintado, vuelve a comprobar cada archivo frente a `seal.json`.
- (9) «Sello de tiempo pendiente»: pide el sello de tiempo para las sesiones cerradas que no lo obtuvieron (TSA inalcanzable al cerrar).
- (10) «Archivar (zip + hash)…» y (11) «Exportar (zip + hash)…»: para casos precintados (secciones 4.9 y 6).
- (12) «Eliminar el caso…»: borra definitivamente un caso abierto; el borrado queda anotado en el registro de casos.
- (13) «Cerrar y sellar el caso…».

![Registros comprobados](../img/es/23_registri_controllati.png)

Tras (1) «Comprobar los registros del caso», la barra (2) muestra el resultado: verde si todo está intacto. Un clic en la barra abre el detalle de la comprobación.

![Consulta en solo lectura](../img/es/24_consultazione.png)

«Consultar (solo lectura)» abre el caso en una ventana aparte: (1) las sesiones, los datos del caso y el registro de auditoría; (2) el contenido del elemento elegido, con hora, tipo y archivo; (3) los datos del archivo elegido (ruta, tamaño, huella anotada, evento del registro) y, debajo, la vista previa con el resultado de la verificación de la huella. (4) «Abrir una copia con el programa predeterminado» abre una copia del archivo (el original nunca se modifica); (5) «Comprobar el registro» recalcula la cadena del registro de auditoría.

### 4.8 Cerrar y precintar el caso

Cuando las adquisiciones han terminado, seleccione el caso y pulse «Cerrar y sellar el caso…».

![Confirmación del precinto](../img/es/25_conferma_sigillo.png)

La ventana de confirmación explica lo que ocurre: WebSnex verifica el registro de auditoría y las huellas de todas las sesiones, crea en la carpeta `reports` los informes PDF definitivos (uno del caso y uno por sesión), escribe `seal.json` con la huella de cada archivo y anota el precinto en el registro. Después los archivos pasan a solo lectura y el caso ya no acepta sesiones. Pulse (1) Sellar el caso (o (2) Cancelar para cancelar).

Con el sello de tiempo activado (pestaña Hora y firma), WebSnex solicita también un sello de tiempo RFC 3161 sobre `seal.json` (`seal.json.tsr`): la fecha del sellado, y con ella los informes, el registro de auditoría y la huella de cada archivo, queda certificada por la TSA y se verifica incluso sin red. Si ninguna TSA responde, el caso se sella igualmente y el registro lo anota.

![Caso precintado](../img/es/26_caso_sigillato.png)

El caso aparece como SELLADO en la lista (1), con sus detalles (2). Los botones (3) «Verificar el sello» y (4) «Archivar (zip + hash)…» ya están activos; la línea de estado (5) indica la huella de `seal.json` y la carpeta de los informes.

![Verificación del precinto](../img/es/27_verifica_sigillo.png)

«Verificar el sello» vuelve a comprobar cada archivo del caso frente a `seal.json` y muestra el resultado.

### 4.9 Archivar el caso

Seleccione el caso precintado y pulse «Archivar (zip + hash)…».

![Confirmación del archivo](../img/es/28_conferma_archivio.png)

El caso se verifica (precinto y huellas), se comprime en un zip, se relee archivo por archivo frente a `seal.json` y se traslada al archivo de casos (`cases\_archivio`) con su huella SHA-256 y una ficha con la información básica. Pulse (1) Archivar.

![Caso archivado](../img/es/29_archiviato.png)

La línea de estado (1) indica el zip creado y su huella. El caso desaparece de la lista de casos abiertos y precintados.

![El filtro Archivo](../img/es/30_archivio.png)

Con el filtro (1) Archivo, la lista (2) muestra los casos archivados y (3) sus detalles. Desde aquí: (4) «Consultar (solo lectura)» abre una copia extraída del zip verificado, (5) «Verificar el zip» vuelve a comprobar el archivo, (6) «Exportar (zip + hash)…» copia el zip en la carpeta que elija (por ejemplo un soporte para entregar) con su huella y un certificado PDF.

La adquisición de demostración ha terminado.

## 5. Qué contiene la carpeta del caso

```
cases\
  DEMO-001-2026\                    el caso
    case.json                       datos del caso
    audit.jsonl                     registro de auditoría encadenado por hash
    20261213-191521\                una sesión (fecha y hora de apertura)
      screenshots\                  capturas (…_visibile.png, …_pagina.png)
      html\                         código fuente de las páginas (DOM)
      network\                      registro HTTP, DNS, whois, traceroute (pcapng y HAR si están activados)
      downloads\                    archivos descargados
      video\                        vídeo de la sesión, si está activado
      manifest.json                 huellas de todos los archivos de la sesión
      manifest.json.sha256
      manifest.json.tsr             sello de tiempo RFC 3161
      manifest.json.p7s             firma del operador, si está activada
      tool-actions.jsonl            acciones de WebSnex en el navegador (comandos, scripts, horas)
    reports\                        informes PDF definitivos (caso y sesiones), con .sha256
    seal.json, .sha256, .tsr        precinto del caso
  _archivio\DEMO-001-2026\          tras archivar: zip, huella y ficha
  _registro-casi.jsonl              registro de borrados, archivos, exportaciones
```

Cada línea de `audit.jsonl` contiene la hora UTC y local, la sesión, el operador, el nombre del PC, el usuario de Windows, una descripción legible de la operación y la huella de la línea anterior. Los informes PDF recogen los datos del caso, el operador, la configuración utilizada, los registros de red, la lista de pruebas con sus huellas, el registro de auditoría completo y el resultado del sello de tiempo y de la firma.

El esquema resume cómo se protegen las pruebas, desde la adquisición hasta la verificación por quien recibe el caso:

![Cómo protege WebSnex las pruebas](../img/es/31_schema_protezione.png)

## 6. Qué hace WebSnex en la página

Una prueba web se sostiene si se puede distinguir lo que había en el sitio de lo que hizo la herramienta. WebSnex lo documenta de tres maneras: esta sección enumera todo lo que hace; cada sesión contiene `tool-actions.jsonl`, con cada comando enviado al navegador (hora al milisegundo, pestaña, acción, huella SHA-256 y texto completo de cada script ejecutado en la página); en el HAR cada solicitud indica de dónde procede. El archivo entra en el manifiesto de la sesión, por lo que queda firmado y sellado con las demás pruebas, y el informe de la sesión lo resume en el capítulo «Huella de la herramienta».

**En la página visitada**

| Acción | Cuándo | Efecto en la página |
|---|---|---|
| Lectura de dirección, título y pestaña en primer plano | en cada captura y en cada carga de página | ninguno: lee `location.href`, `document.title`, `document.visibilityState`, `document.hasFocus()` |
| Código de la página | a petición y, si está activado, en cada carga de página | ninguno: lee el DOM (`outerHTML`) |
| Captura del área visible | a petición y, si está activado, en cada carga de página | ninguno: la imagen la genera el navegador, sin script en la página |
| Captura de la página completa | a petición | **temporal**, véase abajo |
| Apertura de una dirección | dirección inicial o dirección escrita en la ventana de la sesión | navegación, como una dirección escrita por el usuario |
| Captura de vídeo | a petición | **temporal**, véase abajo |

*Página completa.* La página se desplaza desde arriba hasta el final del contenido ya cargado, una pantalla cada vez, con 600 ms de espera y hasta 2,5 s para las imágenes visibles. Los elementos «sticky» pasan a estáticos y los «fixed» (barras, chats, banners) se ocultan a partir de la segunda pantalla, con estilos en línea. Al final, los estilos y la posición de desplazamiento vuelven a como estaban; el número de elementos tocados figura en el registro de auditoría y en el informe. El desplazamiento puede hacer que el sitio cargue más contenido (imágenes que se cargan al hacerse visibles, desplazamiento infinito): son solicitudes reales del sitio, provocadas por el desplazamiento, y en el HAR llevan `during_tool_action`.

*Vídeo.* WebSnex dibuja recuadros numerados sobre los vídeos para que el operador elija cuál capturar y luego los quita; recarga la página, lleva el vídeo al inicio, activa el audio y lo inicia. La grabación (MediaRecorder) se ejecuta en un mundo JavaScript separado (sandbox), que los scripts de la página no ven. Si el archivo original es accesible, se descarga fuera del navegador, por la misma ruta de red y con las cookies de la sesión.

WebSnex no hace clic, no rellena formularios ni acepta banners: lo hace el operador en el navegador, como haría un usuario.

**Qué puede notar el sitio.** El navegador forense es Firefox ESR con un perfil nuevo: sin historial, sin cookies anteriores, caché desactivada si se elige, idiomas preferidos y tamaño de ventana tomados de la configuración. Firefox controlado mediante WebDriver expone `navigator.webdriver = true`, como exige el estándar del W3C: un sitio puede por tanto saber que el navegador está automatizado. WebSnex no lo oculta, porque para ocultarlo tendría que alterar el navegador.

**En el HAR** cada entrada tiene `_websnex.origin`:

- `page`: solicitud de la página visitada;
- `websnex`: pestaña de servicio de WebSnex para comprobar la IP pública (abierta en segundo plano y luego cerrada, no vinculada a las páginas del HAR);
- `browser`: solicitud de Firefox no ligada a una pestaña.

Además, `initiated_by` señala las navegaciones solicitadas mediante WebSnex (dirección del operador, recarga para el vídeo) y `during_tool_action` las solicitudes iniciadas mientras una acción de WebSnex modificaba la página.

**Fuera del navegador** (no en el HAR; anotadas en `tool-actions.jsonl` y en el registro de auditoría):

- NTP hacia el servidor elegido, para comprobar la hora (también al iniciar el programa);
- DNS, whois y traceroute del sitio inicial, si están activados (whois pasa por Tor cuando se usa Tor);
- comprobación de la salida por Tor con check.torproject.org;
- sello de tiempo RFC 3161: a la TSA solo va la huella del manifiesto o del sello, ningún contenido;
- descarga del archivo de vídeo original, al capturar un vídeo.

Los componentes (Firefox ESR, Tor, Wireshark) solo se descargan cuando el operador lo pide en la pestaña Componentes.

## 7. Buenas prácticas y problemas frecuentes

- **Firefox ESR**: para adquisiciones reproducibles, descargue Firefox ESR en la pestaña Componentes: la versión queda fija y se anota en el registro.
- **Hora del PC**: si el indicador *HORA* está amarillo o rojo, corrija el reloj de Windows antes de adquirir.
- **Avisos y solicitudes de acceso**: responda en el navegador forense como lo haría un usuario; las elecciones realizadas quedan en el registro HTTP y en el código fuente.
- **Páginas con desplazamiento infinito**: antes de la captura de la página entera, desplace la página tanto como sea necesario.
- **TSA inalcanzable**: la sesión se cierra igualmente; pida el sello más tarde con «Sello de tiempo pendiente».
- **Idioma**: solo se cambia con el navegador forense cerrado.
- **Exportación**: para entregar un caso, use «Exportar (zip + hash)…»: el zip va acompañado de su huella y de un certificado PDF.
- **Verificación de un caso recibido**: quien recibe el zip abre la pestaña Casos, pulsa «Verificar un caso recibido…» y elige el zip (con su `.sha256` y el certificado PDF al lado). Sin red, WebSnex vuelve a comprobar la huella del zip y la compara con el certificado, luego `seal.json`, la cadena del registro de auditoría, la huella de cada archivo, los manifiestos de las sesiones con firma y sello de tiempo RFC 3161, y vincula los certificados a las raíces de confianza de Windows o a la carpeta `trust` junto al programa (donde se puede añadir, por ejemplo, la raíz de la TSA). El resultado es verde o rojo, con los detalles; la revocación de certificados (CRL/OCSP) no se puede comprobar sin red.
- **Portabilidad**: copie toda la carpeta del programa; los casos siguen la ubicación indicada en Destino.
