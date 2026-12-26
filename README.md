# PIker

Sistema para Raspberry Pi 5: PC portátil con pantalla táctil. Sustituye a PiCore, rehecho desde cero.

## Lo que hay por ahora: pantalla de arranque

1. Logo del estudio (Iker's Studio), debajo «Creado por: Iker Santana» y una barra de carga abajo.
2. Transición suave a un fondo de burbujas de gradiente que se mueven, con un sonido ambiente suave que sube poco a poco y se apaga al final.
3. Saludo: **«Bienvenido, Nombre»** la primera vez, **«Bienvenido de nuevo, Nombre»** en los siguientes arranques.
4. Cambia a **Buenos días / Buenas tardes / Buenas noches, Nombre** según la hora (6-11 días, 12-19 tardes, 20-5 noches). La paleta de colores cambia con ello.
5. Se funde a negro y **se cierra la pantalla: queda el escritorio normal** de Raspberry Pi OS.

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

## Probar en el ordenador

    python3 -m piker.server          # http://127.0.0.1:8080
    PIKER_STATE=/tmp/estado.json PIKER_CONFIG=config/piker.conf.example python3 -m piker.server
    python3 -m unittest discover tests

Con `?rapido=1` en la dirección, los tiempos se acortan (para pruebas).

## En la Pi

`systemd/piker.service` arranca el servidor. `bin/piker-pantalla` abre Chromium en pantalla completa y lo cierra cuando la pantalla de arranque termina (si algo falla, lo cierra igualmente a los 40 s para no tapar el escritorio). Para que se abra al iniciar sesión, copia `config/piker-pantalla.desktop` a `~/.config/autostart/`.
**Todavía no se ha probado en una Raspberry Pi real**: solo en un navegador de pruebas y con tests.
