# 8. Funciones extra

Todo esto es **opcional**. Actívalo cuando ya tengas lo básico funcionando (páginas 1 a 6). Todo está en el panel (System Zone), en la pestaña que se indica.

> Recuerda: ninguna de estas funciones se ha probado todavía en una Pi real. Si una falla, la pestaña **Diagnóstico** te dice por qué.

## Pestañas del panel

| Pestaña | Para qué sirve |
|---|---|
| **Inicio** | Resumen de la Pi (CPU, memoria, temperatura, disco). |
| **Ambiente** | Temperatura, humedad y presión del BME280, con gráfica y botón para bajar CSV. |
| **Mini pantalla** | Elegir qué páginas muestra la OLED y en qué orden. |
| **Pantalla** | Brillo, modo noche y salvapantallas de la pantalla grande. |
| **Audio** | Volumen, salida y micrófono. |
| **Wi-Fi** y **Bluetooth** | Conectarte a redes y aparatos sin salir del panel. |
| **Alarmas** | Alarmas y temporizadores (suenan y salen en la OLED). |
| **Tarjeta SD** | Montar y expulsar tarjetas. |
| **Sistema** | Copias, actualizaciones, reiniciar y apagar. |
| **Diagnóstico** | Comprueba todo y explica qué falla y cómo arreglarlo. |
| **Registro** | Historial de lo que ha pasado (arranques, copias, avisos). |
| **Casa**, **Cámara**, **Voz**, **Música**, **Pi-hole**, **Medios**, **Perfiles**, **Tiempo**, **Notas**, **Juegos** | Ver abajo. |

## Cámara

1. Conecta la cámara USB (con micrófono) a la Pi.
2. Pestaña **Cámara**: ves la imagen en directo (se refresca cada poco), puedes hacer **fotos** y **timelapse**.
3. **Detección de movimiento:** actívala en esa misma pestaña, elige sensibilidad (baja, media, alta). Cuando detecta movimiento guarda una foto y lo avisa en la OLED. Hay 30 s de espera entre avisos.

Si no se ve: `ls /dev/video*` debe mostrar algo. Si no, el cable o el puerto USB.

## Asistente de voz

1. Ejecuta el instalador (descarga modelos, tarda y necesita espacio):

```
sudo /opt/piker/bin/piker-voz-instalar
```

2. Pestaña **Voz** para activarlo y probarlo. Necesita micrófono y altavoz.
3. Órdenes de ejemplo: «anota comprar leche», «qué tiempo hace», temporizadores y alarmas.

## Música

Controla el reproductor que tengas abierto (cualquiera que use MPRIS: Spotify en el navegador, VLC…). Pestaña **Música**: play, pausa, siguiente y anterior. Necesita `playerctl`, que el instalador ya pone.

## Pi-hole (bloqueo de anuncios)

1. Descarga el instalador oficial para **revisarlo antes**:

```
sudo /opt/piker/bin/piker-pihole-instalar
```

2. El script **no instala nada por sí solo**: te dice qué hacer. Léelo y ejecútalo tú si estás de acuerdo.
3. En la pestaña **Pi-hole** verás consultas y bloqueos. Con Pi-hole v6 pon su contraseña en `/etc/piker/piker.conf`, sección `[pihole]`, `password = ...`.

## Medios (Jellyfin)

`sudo /opt/piker/bin/piker-jellyfin-instalar` descarga el instalador oficial para que lo revises. La pestaña **Medios** detecta Jellyfin y lo arranca o lo para.

## Casa (Home Assistant / MQTT)

Apagado por defecto. En `piker.conf`, sección `[mqtt]`, pon `host = ...` (tu servidor MQTT) y actívalo. PIker publica temperatura, humedad, presión y estado, con autodescubrimiento de Home Assistant. Solo habla con el host que tú pongas.

## Tiempo

Apagado por defecto (consulta internet). En la pestaña **Tiempo** pon tu ciudad. Las coordenadas se redondean a 2 decimales y hay caché de 30 minutos.

## Perfiles y Modo Kiosko

En **Perfiles** creas hasta 8 con color y widgets. El Modo Kiosko (selector) muestra el reloj grande y los widgets del perfil activo.

## Gaming Mode

```
sudo /opt/piker/bin/piker-gaming-instalar
```

Instala RetroArch, SuperTuxKart, Minetest y Moonlight (Flatpak). **Steam no funciona de forma nativa en la Pi 5** (es ARM): usa Moonlight para jugar desde otro PC.

## SSD por USB

El SSD (Silicon Power 256 GB con la caja SSK) sirve para **datos y copias**. PIker sigue arrancando desde la microSD. Conéctalo a un puerto USB 3 (azul) y usa la fuente de 27 W.

Siguiente: [Solución de problemas](Solucion-de-problemas)
