# PIker

Sistema para Raspberry Pi 5: PC portátil con pantalla táctil. Sustituye a PiCore, rehecho desde cero.

## Guía paso a paso

Si es tu primera vez, sigue la guía completa en [`docs/wiki/Home.md`](docs/wiki/Home.md): preparar la microSD, montar la Pi, cablear la pantalla pequeña y el sensor (con diagrama), instalar, primer arranque, modos, funciones extra, solución de problemas, mantenimiento y glosario. Cada página termina con una comprobación antes de seguir. Para verla como wiki de GitHub: `./tools/publicar-wiki.sh` (ver el script).

## Pantalla de arranque

1. Logo del estudio (Iker's Studio), debajo «Creado por: Iker Santana» y una barra de carga abajo.
2. Transición suave a un fondo de burbujas de gradiente que se mueven, con un sonido ambiente suave que sube poco a poco y se apaga al final.
3. Saludo: **«Bienvenido, Nombre»** la primera vez, **«Bienvenido de nuevo, Nombre»** en los siguientes arranques.
4. Cambia a **Buenos días / Buenas tardes / Buenas noches, Nombre** según la hora (6-11 días, 12-19 tardes, 20-5 noches). La paleta de colores cambia con ello.
5. Se funde a negro y aparece el **selector de modos**, sobre el mismo fondo de burbujas.

## Selector de modos

Después de la bienvenida eliges a dónde ir:

| Modo | Qué es |
| --- | --- |
| **System Zone** | El panel de PIker a pantalla completa (sistema, ambiente, audio, Wi-Fi, Bluetooth, alarmas...). |
| **Modo Dev** | El mismo panel con la pestaña Dev: consola, servicios, registros y depuración. Entrar desde aquí activa el modo Dev sin tocar `piker.conf`. |
| **Escritorio** | El escritorio normal de Raspberry Pi OS, sin nada más. |
| **Gaming Mode** | El escritorio con fondo de juegos. El fondo es `web/assets/gaming-fondo.png` (se regenera con `python3 tools/gen_fondo_gaming.py`) y en el escritorio aparecen los accesos a los juegos instalados. Al volver al Escritorio se quita el fondo y esos accesos. |

**Cambiar de modo.** En System Zone y en Modo Dev hay un botón **Salir** al final de la barra lateral: el panel se distorsiona, se apaga suave y vuelve el selector. En el Escritorio y en Gaming hay un acceso **«Volver al selector de PIker»** (en el escritorio y en el menú): hace una captura de la pantalla, que se distorsiona y se apaga suave dejando ver el selector. La captura se borra en cuanto eliges otro modo. Si el sistema no tiene `grim` o `scrot`, la vuelta se hace sin la animación de la captura.

Recargar la página durante el mismo arranque no cuenta como «de nuevo»: se recuerda por el identificador de arranque del sistema.

## Logo

`web/assets/logo.png` (PNG con fondo transparente y letras claras). Para cambiarlo, sustituye ese archivo y ajusta `width` y `height` en `web/boot.html`.

## Fuente (Starborn)

Todos los textos de la pantalla de arranque (el saludo y «Creado por: Iker Santana») usan la fuente **Starborn**. El archivo está en `web/assets/Starborn.ttf`; si faltara, se usa una fuente normal de respaldo.

Particularidades de Starborn: la **A se dibuja como una estrella** y no tiene tildes ni ñ. Las tildes y la ñ se componen en `web/boot.js` (letra base + el signo `'` o `~` de la propia fuente). El texto real queda en el atributo `aria-label` del saludo. Revisa la licencia de la fuente antes de usarla en un producto.

## Sonido

Se genera en el navegador (sin archivos de audio). En `/etc/piker/piker.conf`:

    [boot]
    sound = true
    volume = 0.22

`sound = false` lo desactiva. Con `?silencio=1` en la dirección también se silencia (pruebas).

## Nombre

`/etc/piker/piker.conf` (ejemplo en `config/piker.conf.example`):

    [user]
    name = Iker

## Qué incluye

PIker es una capa de sistema y un panel sobre el escritorio normal de Raspberry Pi OS:

| Parte | Qué hace |
| --- | --- |
| **Panel** (`/panel`) | Pestañas: Inicio, Sistema, Ambiente, Tarjeta SD, Audio, Pantalla, Mini pantalla, Chat, Música, Actualizar, Apps y Dev. Se abre con el icono «PIker» del menú. |
| **Sistema** | Temperatura, CPU, memoria, disco, IP y tiempo encendida; aviso si la fuente es floja; copias de seguridad; actualizar (`git pull --ff-only`); reiniciar y apagar con confirmación. |
| **Mini pantalla** | OLED I2C (SSD1306 o SH1106, 128x64 o 128x32): páginas de hora, sistema, red, Wi-Fi (con barras de señal), Bluetooth (dispositivos conectados), ambiente, gráfica de temperatura de 24 h, próxima alarma o temporizador con cuenta atrás, salud y actualizaciones pendientes; más avisos. Eliges cuáles y en qué orden con `[oled] pages`; las que no tienen nada que enseñar se saltan. Se apaga a las horas que elijas. |
| **Primeros pasos** | Guía para dejar todo funcionando: servicios, fuente, I2C, pantalla pequeña, sensor, Wi-Fi, audio, táctil y primera copia. Lo conseguido se marca solo, con consejos si algo falla, y lo que aún no tienes se puede omitir. Se abre sola en System Zone hasta que pulses «Terminar». |
| **Notas** | Lista corta de tareas. Las pendientes se ven en el Modo Kiosko, y por voz: «anota comprar pan». |
| **Tiempo** | Previsión de Open-Meteo (sin cuenta ni clave). **Viene apagado**: al activarlo, PIker envía solo las coordenadas que pongas (redondeadas a 1 km) a open-meteo.com. Guarda el resultado 30 minutos y, sin internet, enseña el último. Por voz: «¿qué tiempo hace?». |
| **Registro** | Qué ha pasado en la Pi cuando no mirabas: arranques, cambios de modo, alarmas, avisos de salud, movimiento, copias y actualizaciones. Se recorta solo. |
| **Cámara** | Vista en directo (una imagen cada par de segundos), hacer fotos, galería y timelapse. Usa rpicam-still, libcamera-still, fswebcam o ffmpeg, lo que haya. Guarda las últimas 300 fotos. Con «Avisar si hay movimiento» compara la imagen cada pocos segundos y, si algo se mueve, guarda una foto y avisa en la OLED (apagado por defecto). |
| **Perfiles** | Cada persona tiene nombre, color y widgets. El activo se ve en el Modo Kiosko y se cambia con un toque (o la tecla P) en el selector. Hasta 8. |
| **Pi-hole** | Estadísticas del bloqueador de anuncios y pausar o reactivar. `sudo bin/piker-pihole-instalar` descarga el instalador oficial para que lo revises tú. Con Pi-hole v6 hay que poner la contraseña en `[pihole]` de `piker.conf`. |
| **Música** | Controla el reproductor que tengas abierto (Spotify, VLC, YouTube Music en el navegador) con `playerctl`. |
| **Sistema** | Ahora con «Buscar novedades» (lista lo que cambia antes de actualizar), actualizar con copia previa y reinicio automático, volver a la versión anterior, y copias que se pueden descargar, restaurar o borrar (al restaurar se guarda antes una copia de lo actual). |
| **Diagnóstico** | Un clic y comprueba servicios, fuente, disco, I2C, pantalla pequeña, sensor, audio, Wi-Fi, Bluetooth, táctil y cámara. Si algo falla, te dice qué mirar. |
| **Voz** | Asistente de voz en español, todo dentro de la Pi. Pulsas el micro (o escribes) y entiende órdenes por reglas: hora y fecha, temperatura y humedad, temporizadores y alarmas, parar o posponer la alarma, volumen, brillo, modo noche y estado de la Pi. Lo que no es una orden se lo pregunta a una IA local (Ollama) si está instalada. Entiende la voz con Whisper y contesta con espeak-ng (o Piper). No hay órdenes de apagar ni reiniciar: eso se hace desde Sistema. |
| **Ambiente** | Sensor BME280: temperatura, humedad y presión, historial con gráfica (1 h, 24 h, 7 d) y alertas en la mini pantalla. |
| **Tarjeta SD** | Detecta tarjetas y memorias USB, importa fotos y vídeos sin sobrescribir nada, y las expulsa con seguridad. |
| **Audio** | Adaptador USB con jack: elegir salida y entrada, volumen (máx. 100 %), silencio, prueba de altavoz y de micrófono. |
| **Pantalla** | Modo noche (automático, siempre o nunca), brillo, salvapantallas con burbujas, reloj y tus fotos. |
| **Gestos** | Deslizar a izquierda o derecha cambia de sección; hacia abajo desde el borde de arriba abre los ajustes rápidos. |
| **Teclado** | Teclado en pantalla en español (ñ, tildes, números y símbolos) que aparece al tocar un campo de texto. |
| **Wi-Fi** | Ver redes, conectar con contraseña (con el teclado en pantalla) y olvidar redes guardadas, con NetworkManager. En «Ajustes avanzados»: encender o apagar el Wi-Fi, ver IP, puerta de enlace, DNS y MAC, IP fija o automática por red, conexión automática, redes ocultas y país del Wi-Fi. La contraseña no aparece en la lista de procesos. |
| **Bluetooth** | Buscar, emparejar (también con PIN, para teclados y ratones), conectar, desconectar, olvidar y marcar de confianza. En «Ajustes avanzados»: encender el adaptador, visibilidad, aceptar emparejamientos y nombre de la Pi. El último que conectes se reconecta solo al encender. |
| **Alarmas** | Alarmas por días de la semana y temporizadores. Al sonar: pantalla completa con sonido suave, «Parar» y «Posponer 5 min», y la mini pantalla parpadea. |
| **Salud** | Avisos de calor, fuente floja, disco o memoria casi llenos, en el Inicio y en la mini pantalla (los críticos, como mucho cada 30 min). |
| **Copia diaria** | Una copia de seguridad automática cada 24 h (`[backup] auto`). |
| **Dev** | Registros, estado de servicios, reinicio de servicios de PIker, comandos de diagnóstico de una lista cerrada y lista de rutas de la API. Desactivado por defecto. |

## Instalar en la Pi

    git clone https://github.com/IkerPlays/PIker.git
    cd PIker
    sudo ./install.sh
    sudo reboot

El instalador pone los archivos en `/opt/piker`, instala lo necesario (`python3-pil`, `python3-smbus`, `i2c-tools`, `udisks2`, `pipewire-pulse`, `brightnessctl`, Chromium), activa I2C, crea `/etc/piker/piker.conf` y activa tres servicios (`piker`, `piker-oled`, `piker-sensor`). `sudo ./install.sh --quitar` lo desinstala sin borrar tu configuración ni tus datos.

## Cableado (pantalla pequeña y sensor)

Los dos usan I2C y pueden compartir los mismos cuatro cables (la OLED en 0x3C y el BME280 en 0x76):

| Pin del módulo | Pin de la Pi |
| --- | --- |
| VCC / VIN | Pin 1 (3,3 V) |
| GND | Pin 6 (GND) |
| SDA | Pin 3 (GPIO 2) |
| SCL | Pin 5 (GPIO 3) |

Para comprobar que la Pi los ve: `sudo i2cdetect -y 1` (también en el panel, pestaña Dev → «i2c»). Debe salir `3c` (OLED) y `76` o `77` (sensor).
Si la imagen de la OLED sale corrida 2 columnas o con basura en el borde, es un chip SH1106: pon `chip = sh1106`. Si sale del revés, `rotate = true`. Si mide 128x32, `height = 32`.

La pantalla pequeña mide unos 22 x 11 mm: los textos largos (nombre de la red Wi-Fi, del aparato Bluetooth, de la alarma, avisos) se acortan con «...» y nada se pega al borde, para que el pequeño desplazamiento anti-quemado no lo recorte. Al sacarla de la caja, quita la lámina protectora transparente que cubre el cristal (lleva una pestaña verde). Si se ve muy tenue o muy brillante, cambia `[oled] contrast` (0-255, por defecto 120).
Si el sensor da una temperatura más alta de lo real (está cerca de la Pi), usa `temp_offset = -2` (o lo que corresponda).

## Configuración

Todo en `/etc/piker/piker.conf` (ejemplo comentado en `config/piker.conf.example`). Los ajustes de pantalla que cambies desde el panel se guardan aparte, en `/var/lib/piker/ajustes.json`, y mandan sobre el archivo.

Seguridad: el servidor solo escucha en `127.0.0.1`, rechaza peticiones con otro `Host`, exige la cabecera `X-Piker` en todas las operaciones que cambian algo, y apagar o reiniciar piden confirmación explícita. El modo Dev no abre ninguna terminal: solo ejecuta comandos de una lista cerrada, sin shell.

## Probar en el ordenador

    python3 -m piker.server          # http://127.0.0.1:8080
    PIKER_STATE=/tmp/estado.json PIKER_CONFIG=config/piker.conf.example python3 -m piker.server
    python3 -m unittest discover tests      # unas 600 pruebas (algunas usan node si está instalado)

Con `?rapido=1` en la dirección, los tiempos se acortan (para pruebas).

## Qué está probado y qué no

Probado con tests automáticos (unos 600) y capturas en un navegador de pruebas: la lógica, las fórmulas del sensor (contra el ejemplo del datasheet de Bosch), el driver de la OLED con un bus I2C simulado, la API, los gestos y el teclado (funciones puras y eventos simulados), el salvapantallas y el modo noche.

**Todavía no se ha probado en una Raspberry Pi real**, ni con la pantalla táctil, la OLED, el BME280, el lector de tarjetas o el adaptador de audio reales. Tampoco el asistente de voz con el micrófono, Whisper, Ollama y espeak-ng reales, ni el audio del servicio (instalado como root: lo apunta a tu sesión de sonido con `XDG_RUNTIME_DIR` y `PULSE_SERVER`). Tampoco el selector de modos sobre un escritorio real: la captura de pantalla (`grim` en Wayland, `scrot` en X11), el cambio de fondo con `pcmanfm` y el cierre de Chromium. Lo más probable que haya que ajustar al tenerlos: el chip y la dirección de la OLED, la dirección del sensor, el nombre de los dispositivos de audio y que `brightnessctl` funcione con tu pantalla (muchas pantallas HDMI no permiten cambiar el brillo por software; en ese caso el modo noche solo oscurece la imagen). El salvapantallas y el teclado funcionan dentro del panel de PIker, no sobre todo el escritorio de Raspberry Pi OS.

## Modo Kiosko, mando y modo seguro

El selector tiene un quinto modo: **Modo Kiosko**, con un reloj grande y los widgets de tu perfil (ambiente, la Pi, próxima alarma, música, Pi-hole). Se mueve solito unos píxeles para no marcar la pantalla. Se sale con el botón Salir, con Escape o con el botón B del mando.

El selector se maneja con las flechas y Intro, o con un mando (cruceta o palanca, A para elegir, LB/RB cambian de perfil). El mando funciona si Chromium lo reconoce; hay que pulsar un botón una vez para que lo detecte.

**Modo seguro**: si la bienvenida no termina, o Chromium se cae más de tres veces seguidas, el lanzador no deja la pantalla en negro ni tapando el escritorio: abre el selector con un aviso.

## Asistente de voz: instalación

Las órdenes escritas funcionan sin instalar nada. Para hablar: `sudo /opt/piker/bin/piker-voz-instalar` (instala espeak-ng, el micrófono, Whisper en un entorno aparte, `/opt/piker/venv`, y la **IA local obligatoria**: Ollama y su modelo, todo sin internet después de la descarga). Ejecuta el instalador oficial de Ollama y guarda una copia en `/root/ollama-install.sh`. Solo para pruebas: `--sin-ia`. Los modelos se eligen en la sección `[voz]` de `piker.conf` (`whisper_model`: tiny, base o small; `ollama_model`). La IA solo acepta una dirección de esta misma Pi y solo contesta con texto: nunca ejecuta nada. Las alarmas por voz se repiten cada semana ese día; se borran desde la pestaña Alarmas.

## Gaming Mode: aplicaciones

`sudo /opt/piker/bin/piker-gaming-instalar` instala RetroArch, SuperTuxKart, Minetest y Moonlight (Flatpak); si una falla, las demás siguen. La pestaña **Juegos** del panel muestra qué está instalado. **Steam no corre de forma nativa en la Pi 5** (es ARM): para jugar a tu biblioteca usa Moonlight desde un PC con Sunshine o GeForce, o Steam Link. RetroPie se instala aparte siguiendo su guía. Las ROMs las pones tú, solo de juegos que tengas legalmente.

## Pantalla de arranque en la Pi

`bin/piker-pantalla` abre Chromium en pantalla completa y lo mantiene abierto en el selector, System Zone y Modo Dev; lo cierra al elegir Escritorio o Gaming (si la bienvenida falla, lo cierra igualmente a los 40 s para no tapar el escritorio). `bin/piker-selector` es el «Volver al selector» y `bin/piker-modo` ajusta el fondo de pantalla del modo. El instalador deja la pantalla en el autoarranque y el acceso al selector en el escritorio y en el menú.

## Novedades: chat, música, voz en todos los modos, actualizador y apps

- **Chat** (`piker-panel chat`): conversaciones largas con la IA local, guardadas en `chats.json`.
- **Música**: `mpv` en segundo plano (control por socket IPC); biblioteca de `~/Música`, `/mnt/*` y `[musica] carpetas`. Sigue sonando al cerrar la ventana (`KillMode=process` en el servicio).
- **Voz en todos los modos**: botón flotante en selector, panel y kiosko; `bin/piker-hablar`; botón Tk (`bin/piker-voz-boton`) en escritorio y gaming (sin probar en una Pi real).
- **Actualizador**: `piker/actualizador.py` corre como trabajo `systemd-run` fuera del servicio (que está en sandbox). Al arrancar (30 s) y cada `[actualizar] revisar_min` minutos busca novedades de PIker, Pi-hole, Flatpak y apt; `bin/piker-actualizador-aviso` (sesión de usuario) mira cada 30 s y abre la ventana «Actualizaciones».
- **Apps** (`piker/apps.py`): Legcord (Discord), VLC y Telegram con Flatpak; opcionales Vesktop, Firefox, LibreOffice, GIMP, Audacity. El Discord oficial no tiene versión ARM en Flathub.
- **Pi-Apps**: `bin/piker-pipapps-instalar` descarga el instalador oficial (`Botspot/pi-apps`), guarda una copia en `/root/pi-apps-install.sh` y lo ejecuta con tu usuario (no admite root). `install.sh` lo hace al final salvo con `--sin-apps`.
- **SSD**: `sudo bin/piker-ssd-preparar` (asistente con doble confirmación; nunca ofrece la microSD).
- Se quitaron Jellyfin, Home Assistant y MQTT. Guías nuevas en la wiki: *Pi-hole paso a paso* y *Disco SSD paso a paso*.
