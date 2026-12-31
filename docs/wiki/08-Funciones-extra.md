# 8. Funciones extra

Todo esto es **opcional**. Hazlo cuando lo básico (páginas 1 a 6) ya funcione. Cada función sigue el mismo esquema: **qué es**, **qué necesitas**, **pasos**, **cómo saber que funciona** y **si falla**.

> Ninguna se ha probado todavía en una Pi real. Si algo no va, abre la pestaña **Diagnóstico** del panel, y si no lo explica, mira [Solución de problemas](Solucion-de-problemas).

**Cómo llegar a las pestañas:** abre System Zone desde el selector. Las pestañas están en la barra lateral. Si no ves una, desliza la barra hacia abajo.

**Cómo editar `piker.conf`** (lo piden varias funciones):

```
sudo nano /etc/piker/piker.conf
```

Cambias la línea, pulsas `Ctrl+O`, Intro, `Ctrl+X`. Después reinicia PIker: `sudo systemctl restart piker`.

## Índice

1. [Cámara y detección de movimiento](#1-cámara-y-detección-de-movimiento)
2. [Asistente de voz (en todos los modos)](#2-asistente-de-voz-en-todos-los-modos)
3. [Música (reproductor en segundo plano)](#3-música-reproductor-en-segundo-plano)
4. [Pi-hole (bloqueo de anuncios)](#4-pi-hole-bloqueo-de-anuncios)
5. [Chat con la IA (app de escritorio)](#5-chat-con-la-ia-app-de-escritorio)
6. [Actualizaciones automáticas](#6-actualizaciones-automáticas)
7. [Apps preinstaladas (Discord y más)](#7-apps-preinstaladas-discord-y-más)
8. [Tiempo](#8-tiempo)
9. [Notas](#9-notas)
10. [Perfiles y Modo Kiosko](#10-perfiles-y-modo-kiosko)
11. [Gaming Mode](#11-gaming-mode)
12. [SSD por USB](#12-ssd-por-usb)
13. [Pestañas pequeñas](#13-pestañas-pequeñas)

---

## 1. Cámara y detección de movimiento

**Qué es:** ver lo que ve la cámara, hacer fotos y timelapse, y que PIker te avise si algo se mueve.

**Qué necesitas:** la cámara USB conectada. Su micrófono no se usa aquí.

**Pasos**
1. Conecta la cámara a un puerto USB de la Pi.
2. Comprueba que la ve. En la terminal: `ls /dev/video*`. Debe salir algo como `/dev/video0`.
3. Abre la pestaña **Cámara**. Si todo va bien pone **«Cámara detectada.»**
4. **Ver en directo:** la imagen se refresca cada pocos segundos (no es vídeo continuo).
5. **Foto:** pulsa el botón de hacer foto. Aparece en **Fotos guardadas** (máximo 300; si hay más, se borran las más antiguas).
6. **Timelapse:** elige **Una foto cada** (segundos) y **Número de fotos**, y arráncalo. **Parar** lo detiene.
7. **Detección de movimiento:** marca **Activar la detección de movimiento**, elige **Sensibilidad** (baja, media o alta) y deja marcado **Avisar si hay movimiento**. Cuando detecta algo guarda una foto y muestra un aviso en la pantalla pequeña. Entre dos avisos esperará 30 segundos.

**Cómo saber que funciona:** haz una foto y sale en la galería. Para el movimiento, activa la sensibilidad **alta**, agita la mano delante de la cámara y mira que aparece una foto nueva.

**Si falla**
- «Sin cámara»: `ls /dev/video*` no muestra nada. Cambia de cable o de puerto USB.
- Imagen negra: tapa del objetivo o poca luz.
- Demasiados avisos: baja la sensibilidad a **baja**.
- Privacidad: las fotos se quedan en la Pi, no se envían a ningún sitio.

---

## 2. Asistente de voz (en todos los modos)

**Qué es:** hablas y PIker te entiende y te responde. Todo corre en la propia Pi, sin enviar audio fuera.

**Qué necesitas:** micrófono (el de la cámara sirve), altavoz, internet **solo para instalar**, 2-3 GB libres y paciencia: la primera instalación descarga Whisper y la IA.

**Pasos**
1. Instala (con internet):

```
sudo /opt/piker/bin/piker-voz-instalar
```

Instala la voz (espeak-ng), Whisper (entiende lo que dices) y la **IA local** (Ollama con el modelo `qwen2.5:1.5b`, ~1 GB). La IA es **obligatoria** y funciona **sin internet** una vez descargada. Descarga el instalador oficial de Ollama, lo ejecuta y guarda una copia en `/root/ollama-install.sh`. Tarda bastante la primera vez; necesita internet y 2-3 GB libres.

Solo para pruebas rápidas sin IA: `sudo /opt/piker/bin/piker-voz-instalar --sin-ia`.

2. Abre la pestaña **Voz**. Si falta algo, te lo dice en rojo; no debe poner «IA local (Ollama)».
3. Escribe una orden en el cuadro y pulsa **Enviar** (es la forma más segura de empezar).
4. Para hablar, pulsa el **botón del micrófono**. Verás **«Escuchando… habla ahora.»** durante 5 segundos. Habla claro y cerca.

**Órdenes de ejemplo (de la propia pestaña):** «Pon un temporizador de cinco minutos», «Despiértame a las siete y media», «Pon el brillo al cincuenta», «Activa el modo noche». También «anota comprar leche» y «qué tiempo hace». Y **«resumen del día»** (o «qué tengo hoy»): te cuenta la fecha y la hora, el tiempo, lo próximo que va a sonar, tus notas pendientes, la temperatura de casa y si hay actualizaciones; lo que no esté disponible se salta.

**Cómo saber que funciona:** escribe «pon un temporizador de un minuto» y pulsa Enviar. Debe contestar y aparecer en **Alarmas**. Para la IA, escribe una pregunta libre («¿cuántos días tiene febrero?»): debe contestar con texto. Comprueba también en terminal: `ollama list` debe mostrar `qwen2.5:1.5b`.

**Dónde está el botón de voz en cada modo**

| Modo | Cómo hablar |
|---|---|
| Selector, System Zone, Kiosko | Botón flotante del micrófono, abajo a la derecha. |
| Escritorio y Gaming Mode | Botón flotante **siempre visible** (arranca solo al iniciar sesión) y el acceso directo **«Hablar con PIker»** del escritorio. |
| Cualquiera, por terminal | `/opt/piker/bin/piker-hablar` (escucha) o `piker-hablar "pon un temporizador de 5 minutos"`. |

> El botón flotante del escritorio y Gaming Mode usa Tk (`python3-tk`) y **todavía no se ha probado en una Pi real**. Si no aparece, usa el acceso directo o `piker-hablar`.

**Si falla**
- No te entiende: acércate al micro, mira en **Audio** que la entrada es la correcta.
- No habla: sube el volumen en **Audio**; mira `hablar = true` en `[voz]`.
- Va lento: en `[voz]` pon `whisper_model = tiny` (más rápido, menos preciso).
- Idioma: `idioma = es`.

---

## 3. Música (reproductor en segundo plano)

**Qué es:** una app de música propia. Reproduce los archivos de tu Pi (mp3, flac, ogg, opus, m4a, wav…) **en segundo plano**: puedes cerrar la ventana, cambiar de modo o abrir otra cosa y **la música sigue sonando**.

**Qué necesitas:** música en la Pi. Se busca sola en `/var/lib/piker/musica`, en tu carpeta **Música** (`~/Música` o `~/Music`) y en discos USB o SSD (`/mnt/…`, `/media/…`). El instalador ya pone `mpv`.

**Pasos**
1. Copia música a tu carpeta **Música** (por ejemplo con un pendrive o desde Windows con `scp`).
2. Abre **Música** desde el menú de aplicaciones (o el acceso directo del escritorio, o la pestaña Música).
3. Pulsa una canción, o **Reproducir todo** / **Aleatorio**. Usa anterior, pausa, siguiente y el volumen. Hay buscador.
4. Cierra la ventana: sigue sonando. Para pararla, vuelve a abrir la app y pulsa **Parar**.

**Cola:** en la biblioteca, **Siguiente** hace que suene justo después de la actual y **A la cola** la pone al final. La sección **Cola** deja saltar a una canción, subirla, bajarla o quitarla.

**Letras:** deja un archivo con el **mismo nombre** junto a la canción (`cancion.mp3` y `cancion.lrc`, o `cancion.txt`). Con `.lrc` la letra va **sincronizada** y se resalta la línea que suena; con `.txt` se ve entera. PIker no descarga letras de internet: las pones tú.

**Por voz:** «pon música», «música aleatoria», «siguiente», «anterior», «pausa», «para la música». También por nombre: «pon la canción *X*», «pon la canción *X* a continuación», «añade la canción *X* a la cola» y «qué suena».

**Otras carpetas:** en `piker.conf`, `[musica]` → `carpetas = /mnt/ssd/Música, /otra/carpeta`.

**Si falla**
- **«Falta el reproductor: mpv»:** `sudo apt install -y mpv`.
- **«No hay música»:** deja archivos en una de las carpetas de arriba y pulsa **Actualizar biblioteca**.
- La música se corta si **reinicias PIker** o actualizas: es normal; vuelve a darle a play.
- Si usas YouTube Music o Spotify en el navegador, la app los muestra y controla también (necesita `playerctl`).

---

## 4. Pi-hole (bloqueo de anuncios)

**Qué es:** un bloqueador de anuncios para **todos los aparatos de tu red** que vive en la Pi. PIker muestra sus estadísticas y deja pausarlo.

**Es la parte más delicada de la guía** porque hay que darle a la Pi una **IP fija** y cambiar el **DNS del router**. Tiene su propia página, con todo explicado paso a paso (cómo apuntar la IP y la MAC, reserva en el router, IP fija con `nmcli`, qué contestar en el asistente, cómo probarlo y cómo deshacerlo en 1 minuto):

**[Pi-hole paso a paso](Pi-hole)**

Resumen de lo que vas a hacer: 1) IP fija a la Pi. 2) `sudo /opt/piker/bin/piker-pihole-instalar` y revisar/ejecutar el instalador. 3) Probar con `nslookup doubleclick.net 127.0.0.1`. 4) Poner la IP de la Pi como DNS del router. 5) Ver estadísticas en la pestaña **Pi-hole**.

---

## 5. Chat con la IA (app de escritorio)

**Qué es:** una conversación larga con la IA **local** (la misma de la voz, sin internet) que **guarda su historial**. Está en el menú de aplicaciones como **PIker Chat** y en el escritorio. Se abre en su propia ventana, sin barra lateral.

**Qué necesitas:** la IA instalada (`piker-voz-instalar`, página 2 de esta guía).

**Pasos**
1. Abre **PIker Chat**. A la izquierda están tus conversaciones; **Nueva** empieza otra.
2. Escribe y pulsa **Intro** (o **Dictar** para hablar: transcribe tu voz al cuadro).
3. Cierra y abre cuando quieras: **las conversaciones se quedan guardadas** (hasta 60, con 500 mensajes cada una).
4. **Renombrar**, **Exportar** (descarga la conversación en texto) y **Borrar** están arriba.

**Si falla**
- **«La IA local no responde»:** mira que `ollama list` muestre el modelo y que `systemctl status ollama` esté activo. Tu pregunta **queda guardada** aunque la IA falle.
- Va lenta: una Pi 5 con un modelo de 1.5 B tarda unos segundos por respuesta. Es normal, y más cuanto más larga es la conversación.

---

## 6. Actualizaciones automáticas

**Qué es:** PIker mira solo si hay novedades de **PIker, Pi-hole, tus aplicaciones y el sistema**, abre un panel con la lista y **las descarga e instala automáticamente**. Antes de actualizar PIker hace una copia de seguridad.

**Cómo funciona exactamente**
- **Al encender la Pi** (a los ~30 segundos) y **luego cada 30 minutos** (configurable) busca novedades en internet.
- Un vigía comprueba **cada 30 segundos** el estado (es una consulta local, sin internet) y, cuando hay algo que instalar, **abre la ventana «Actualizaciones»** mostrando cada elemento: *Pendiente → Instalando → Hecho*. Cuando todo está al día se cierra sola a los 20 segundos. Si la cierras tú, no vuelve a molestar por esa misma lista.
- Si algo falla, la ventana se queda abierta con el error y el registro técnico.

**En la mini pantalla** aparece una página «N actualizaciones» (o «Instalando…» / «Fallo al actualizar») mientras haya algo; si no hay nada, se salta sola. Si cambiaste `[oled] pages` en `piker.conf`, añade `actualizaciones` a la lista.

**Botones de la pestaña Actualizar:** **Buscar ahora** y **Actualizar todo ahora**.

**Ajustes** (`sudo nano /etc/piker/piker.conf`):

```
[actualizar]
automatico = true            # false: solo avisa, instalas tú con el botón
revisar_min = 30             # cada cuántos minutos busca en internet (mínimo 1)
abrir_panel = true           # false: no abre ventana, solo se ve en la pestaña
componentes = piker,pihole,apps,sistema
```

Para el «cada 30 segundos» **de internet** pon `revisar_min = 1` (no conviene: gasta datos y batería de la red).

> Se instala en segundo plano fuera de PIker, así que **PIker puede reiniciarse al final**: es normal. Si pone «Hace falta reiniciar», reinicia la Pi cuando te venga bien. **No se ha probado en una Pi real todavía.**

---

## 7. Apps preinstaladas (Discord y más)

**Qué es:** aplicaciones de escritorio que se instalan desde **Flathub** (Flatpak) y salen en el menú de aplicaciones. La pestaña **Apps** las instala y las quita con un botón.

**Vienen con PIker (instaladas por `install.sh`, tarda unos minutos):**

| App | Para qué |
|---|---|
| **Legcord** | Discord (chats, servidores y voz) |
| **VLC** | Vídeo y música de cualquier formato |
| **Telegram** | Mensajería |

**Pi-Apps** también viene preinstalado: es una tienda con cientos de aplicaciones y juegos hechos para la Raspberry Pi (navegadores, editores, emuladores, herramientas). Se instala con su instalador oficial (`sudo /opt/piker/bin/piker-pipapps-instalar`; deja una copia en `/root/pi-apps-install.sh`), con tu usuario normal, y queda en `~/pi-apps` y en el menú de aplicaciones. En la pestaña Apps hay un botón para instalarlo o abrirlo. Solo funciona en Raspberry Pi (procesador ARM) y necesita que tu usuario pueda usar `sudo` sin contraseña, que es lo normal en Raspberry Pi OS.

Cada app instalada tiene un botón **Abrir** en la pestaña Apps.

**Opcionales (botón Instalar en la pestaña Apps):** Vesktop (otro Discord), Firefox, LibreOffice (>1 GB), GIMP y Audacity.

**¿Por qué Legcord y no el Discord oficial?** El Discord oficial no tiene versión para la Pi (ARM) en Linux. Legcord y Vesktop sí la tienen y usan tu misma cuenta. **Legcord** es ligero y sencillo; **Vesktop** tiene más ajustes y plugins. Elige uno, no hace falta tener los dos. (Lo comprobamos en Flathub para ARM64; el funcionamiento real en tu Pi no está probado.)

**Si falla:** necesita internet y espacio. Mira el **registro técnico** de la pestaña. Por terminal: `sudo /opt/piker/bin/piker-apps-instalar --basicas`.

---

## 8. Tiempo

**Qué es:** el tiempo de tu ciudad en el panel, en el kiosko y con aviso de lluvia por voz.

**Qué necesitas:** internet. Está **apagado por defecto** porque consulta un servicio externo (Open-Meteo).

**Pasos**
1. Pestaña **Tiempo**.
2. Marca **Activar el tiempo**.
3. Rellena **Nombre del lugar**, **Latitud** y **Longitud**. Las encuentras buscando tu ciudad en un mapa (por ejemplo `40.42` y `-3.70` para Madrid).
4. Pulsa **Guardar**. Verás **«Guardado»**.

**Privacidad:** las coordenadas se redondean a 2 decimales (unos 1000 m) antes de enviarse. Se guarda caché 30 minutos y, sin internet, enseña el último dato.

---

## 9. Notas

**Qué es:** notas y tareas rápidas, también por voz.

**Pasos:** pestaña **Notas**, escribe en **«Escribe una nota o tarea»** y pulsa **Añadir**. Por voz: «anota comprar leche». Se borran con **Borrar**. Se guardan en la Pi.

---

## 10. Perfiles y Modo Kiosko

**Qué es:** el **Modo Kiosko** es una pantalla de mesa con un reloj grande y widgets. Los **perfiles** deciden qué widgets y qué color se ven.

**Pasos**
1. Pestaña **Perfiles** → **Crear perfil**. Dale un **Nombre**, un color y marca los widgets que quieres: reloj, ambiente, música, alarmas, Pi-hole, sistema, tiempo o notas. Hasta 8 perfiles.
2. **Guardar cambios** y **Usar este** para activarlo.
3. En el selector, elige **Modo Kiosko**.
4. Para salir: `Escape`, el botón **B** del mando, o el botón de salir.
5. Para cambiar de perfil sin salir: tecla **P** en el selector.

Un widget solo enseña datos si esa función está activa (el de Pi-hole, si tienes Pi-hole; el del tiempo, si lo activaste).

---

## 11. Gaming Mode

**Qué es:** el escritorio con fondo de juegos y accesos directos.

**Pasos**
1. Instala los juegos:

```
sudo /opt/piker/bin/piker-gaming-instalar
```

Instala RetroArch, SuperTuxKart, Minetest y Moonlight. Si uno falla, el resto sigue.
2. Pestaña **Juegos**: dice qué está instalado.
3. Elige **Gaming Mode** en el selector.

**Importante:** **Steam no corre de forma nativa en la Pi 5** (es ARM). Para jugar a tu biblioteca usa **Moonlight** desde otro PC con Steam. Los pasos completos están en [Jugar desde tu PC (Sunshine y Moonlight)](Jugar-desde-tu-PC).

---

## 12. SSD por USB

**Qué es:** un disco extra para copias, música y vídeos. PIker sigue arrancando de la microSD.

Tiene su propia página, con cómo reconocer el disco con `lsblk`, **formatear con un asistente seguro** (o con ventanas, o a mano), dejarlo fijo en `/etc/fstab`, usarlo desde PIker y quitarlo sin riesgo: **[Disco SSD paso a paso](Disco-SSD)**.

Resumen: conéctalo a un puerto azul con la fuente de 27 W, mira `lsblk`, y ejecuta `sudo /opt/piker/bin/piker-ssd-preparar`. **Formatear borra todo el disco.**

---

## 13. Pestañas pequeñas

- **Mini pantalla:** qué páginas muestra la OLED y su orden.
- **Pantalla:** brillo, modo noche y salvapantallas.
- **Audio:** volumen, salida y entrada de micrófono.
- **Tarjeta SD:** montar y expulsar tarjetas. Las fotos que importes alimentan el salvapantallas.
- **Alarmas:** alarmas y temporizadores (suenan y salen en la OLED).
- **Registro:** historial de lo ocurrido (arranques, copias, avisos).

Siguiente: [Solución de problemas](Solucion-de-problemas)
