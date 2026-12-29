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
2. [Asistente de voz](#2-asistente-de-voz)
3. [Música](#3-música)
4. [Pi-hole (bloqueo de anuncios)](#4-pi-hole-bloqueo-de-anuncios)
5. [Medios (Jellyfin)](#5-medios-jellyfin)
6. [Casa (Home Assistant y MQTT)](#6-casa-home-assistant-y-mqtt)
7. [Tiempo](#7-tiempo)
8. [Notas](#8-notas)
9. [Perfiles y Modo Kiosko](#9-perfiles-y-modo-kiosko)
10. [Gaming Mode](#10-gaming-mode)
11. [SSD por USB](#11-ssd-por-usb)
12. [Pestañas pequeñas](#12-pestañas-pequeñas)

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

## 2. Asistente de voz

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

**Órdenes de ejemplo (de la propia pestaña):** «Pon un temporizador de cinco minutos», «Despiértame a las siete y media», «Pon el brillo al cincuenta», «Activa el modo noche». También «anota comprar leche» y «qué tiempo hace».

**Cómo saber que funciona:** escribe «pon un temporizador de un minuto» y pulsa Enviar. Debe contestar y aparecer en **Alarmas**. Para la IA, escribe una pregunta libre («¿cuántos días tiene febrero?»): debe contestar con texto. Comprueba también en terminal: `ollama list` debe mostrar `qwen2.5:1.5b`.

**Si falla**
- No te entiende: acércate al micro, mira en **Audio** que la entrada es la correcta.
- No habla: sube el volumen en **Audio**; mira `hablar = true` en `[voz]`.
- Va lento: en `[voz]` pon `whisper_model = tiny` (más rápido, menos preciso).
- Idioma: `idioma = es`.

---

## 3. Música

**Qué es:** unos botones para controlar lo que suena en la Pi: play, pausa, anterior y siguiente.

**Qué necesitas:** un reproductor abierto que lo permita (casi todos: navegador con YouTube Music o Spotify web, VLC…). El instalador ya pone `playerctl`.

**Pasos**
1. Abre algo que reproduzca sonido.
2. Pestaña **Música**.
3. Verás **«Sonando ahora»** con el título. Usa **Anterior**, el botón central y **Siguiente**.

**Cómo saber que funciona:** el título coincide con lo que suena y pausar de verdad lo pausa.

**Si falla:** **«Nada sonando»** significa que no hay ningún reproductor compatible abierto. **«Sin controlador»** es que falta `playerctl`: `sudo apt install -y playerctl`.

---

## 4. Pi-hole (bloqueo de anuncios)

**Qué es:** un bloqueador de anuncios para **todos los aparatos de tu red**, que vive en la Pi. PIker solo muestra sus estadísticas.

**Qué necesitas:** que la Pi tenga una **IP fija** y poder cambiar el DNS de tu router. Es la parte más delicada de la guía: si tu router no deja cambiar el DNS, Pi-hole no bloqueará nada en la red (pero tampoco rompe nada).

**Pasos**
1. Descarga el instalador oficial para revisarlo:

```
sudo /opt/piker/bin/piker-pihole-instalar
```

2. Léelo: `less /root/pihole-install.sh` (sal con `q`).
3. Ejecútalo tú, si estás de acuerdo: `sudo bash /root/pihole-install.sh`. Te hará preguntas. Elige la red de la Pi y deja activo el panel web.
4. Apunta la **contraseña** que te muestra al final.
5. Pon una **IP fija** a la Pi en tu router y usa esa IP como **DNS** del router.
6. Con **Pi-hole v6**, pon la contraseña en `/etc/piker/piker.conf`:

```
[pihole]
url = http://127.0.0.1
password = TU_CONTRASEÑA
```

y reinicia PIker.
7. Abre la pestaña **Pi-hole**: verás **Consultas hoy**, **Bloqueadas**, **Porcentaje** y **Dominios en la lista**.

**Pausar el bloqueo** (si una web no carga): **Pausar 5 minutos**, **Pausar 1 hora** y **Reactivar el bloqueo**.

**Cómo saber que funciona:** las consultas suben al navegar desde otro aparato de tu casa.

**Si falla:** **«No puedo leer las estadísticas ahora.»** suele ser la contraseña de v6. Pi-hole usa el puerto 80 y PIker el 8080, así que no chocan.

---

## 5. Medios (Jellyfin)

**Qué es:** tu propio «Netflix» con tus películas, series y música, accesible desde cualquier aparato de casa.

**Qué necesitas:** espacio (lo ideal es el SSD) y archivos de vídeo o música.

**Pasos**
1. Descarga el instalador oficial: `sudo /opt/piker/bin/piker-jellyfin-instalar`.
2. Revísalo (`less /root/jellyfin-install.sh`) y ejecútalo: `sudo bash /root/jellyfin-install.sh`.
3. Desde otro aparato abre `http://IP-DE-LA-PI:8096` y sigue el asistente (usuario, contraseña, bibliotecas).
4. Añade como biblioteca la carpeta con tus películas (por ejemplo, en el SSD).
5. Pestaña **Medios** de PIker: dice **En marcha** o **Apagado**, con botones **Encender** y **Apagar**.

**Consejo:** Jellyfin gasta CPU y calienta mientras se usa. Apágalo desde **Medios** cuando no lo necesites.

---

## 6. Casa (Home Assistant y MQTT)

**Qué es:** PIker publica la temperatura, humedad y presión en tu **servidor MQTT** (el de Home Assistant, por ejemplo) para usarlos en tu domótica.

**Qué necesitas:** un servidor MQTT en tu red (Mosquitto o el complemento de Home Assistant). **Si no tienes ninguno, sáltate esta sección.**

**Pasos**
1. Edita `/etc/piker/piker.conf`:

```
[mqtt]
enabled = true
host = 192.168.1.50
port = 1883
user = tu_usuario
password = tu_contraseña
```

2. Reinicia: `sudo systemctl restart piker`.
3. Abre la pestaña **Casa**: pone **Activado** o **Sin servidor**. El botón **Enviar prueba** manda un mensaje.
4. En Home Assistant, los sensores aparecen solos (`discovery = true`).

**Privacidad:** PIker solo habla con el `host` que pongas. Apagado por defecto.

**Si falla:** «Sin servidor» = IP, puerto, usuario o contraseña mal, o el servidor está apagado.

---

## 7. Tiempo

**Qué es:** el tiempo de tu ciudad en el panel, en el kiosko y con aviso de lluvia por voz.

**Qué necesitas:** internet. Está **apagado por defecto** porque consulta un servicio externo (Open-Meteo).

**Pasos**
1. Pestaña **Tiempo**.
2. Marca **Activar el tiempo**.
3. Rellena **Nombre del lugar**, **Latitud** y **Longitud**. Las encuentras buscando tu ciudad en un mapa (por ejemplo `40.42` y `-3.70` para Madrid).
4. Pulsa **Guardar**. Verás **«Guardado»**.

**Privacidad:** las coordenadas se redondean a 2 decimales (unos 1000 m) antes de enviarse. Se guarda caché 30 minutos y, sin internet, enseña el último dato.

---

## 8. Notas

**Qué es:** notas y tareas rápidas, también por voz.

**Pasos:** pestaña **Notas**, escribe en **«Escribe una nota o tarea»** y pulsa **Añadir**. Por voz: «anota comprar leche». Se borran con **Borrar**. Se guardan en la Pi.

---

## 9. Perfiles y Modo Kiosko

**Qué es:** el **Modo Kiosko** es una pantalla de mesa con un reloj grande y widgets. Los **perfiles** deciden qué widgets y qué color se ven.

**Pasos**
1. Pestaña **Perfiles** → **Crear perfil**. Dale un **Nombre**, un color y marca los widgets que quieres: reloj, ambiente, música, alarmas, Pi-hole, sistema, tiempo o notas. Hasta 8 perfiles.
2. **Guardar cambios** y **Usar este** para activarlo.
3. En el selector, elige **Modo Kiosko**.
4. Para salir: `Escape`, el botón **B** del mando, o el botón de salir.
5. Para cambiar de perfil sin salir: tecla **P** en el selector.

Un widget solo enseña datos si esa función está activa (el de Pi-hole, si tienes Pi-hole; el del tiempo, si lo activaste).

---

## 10. Gaming Mode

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

## 11. SSD por USB

**Qué es:** un disco extra para datos y copias. PIker sigue arrancando de la microSD.

**Pasos:** conéctalo a un puerto USB 3 (azul) con la **fuente de 27 W**. Mira en `lsblk` que aparece (`sda`). Formatéalo y móntalo solo cuando sepas qué disco es: **formatear borra todo lo que tenga**.

---

## 12. Pestañas pequeñas

- **Mini pantalla:** qué páginas muestra la OLED y su orden.
- **Pantalla:** brillo, modo noche y salvapantallas.
- **Audio:** volumen, salida y entrada de micrófono.
- **Tarjeta SD:** montar y expulsar tarjetas. Las fotos que importes alimentan el salvapantallas.
- **Alarmas:** alarmas y temporizadores (suenan y salen en la OLED).
- **Registro:** historial de lo ocurrido (arranques, copias, avisos).

Siguiente: [Solución de problemas](Solucion-de-problemas)
