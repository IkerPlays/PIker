# PIker

Sistema para Raspberry Pi 5: PC portátil con pantalla táctil. Sustituye a PiCore, rehecho desde cero.

## Lo que hay por ahora: pantalla de arranque

1. Logo del estudio con una barra de carga abajo.
2. Transición suave a un fondo de burbujas de gradiente y un anillo giratorio.
3. Saludo: **«Bienvenido, Nombre»** la primera vez, **«Bienvenido de nuevo, Nombre»** en los siguientes arranques.
4. Cambia a **Buenos días / Buenas tardes / Buenas noches, Nombre** según la hora (6-11 días, 12-19 tardes, 20-5 noches). La paleta de colores cambia con ello.

Recargar la página durante el mismo arranque no cuenta como «de nuevo»: se recuerda por el identificador de arranque del sistema.

## Cambiar el logo

Sustituye `web/assets/logo.svg` por el de tu estudio (el actual es provisional). Un SVG con fondo transparente queda mejor; también vale PNG si cambias la ruta en `web/boot.html`.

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

`systemd/piker.service` arranca el servidor y `bin/piker-pantalla` abre Chromium en pantalla completa.
**Todavía no se ha probado en una Raspberry Pi real**: solo en un navegador de pruebas y con tests.
