# 5. Instalar PIker

## Antes de empezar

- La Pi arranca, tiene **internet** y has hecho `sudo apt full-upgrade` (página 2).
- Para la pantalla pequeña y el sensor, ya viste `3c` (y `76`) con `i2cdetect`. Si aún no tienes los cables, **puedes instalar igualmente**: la pantalla pequeña se activará cuando la conectes.

## Paso 1. Instalar git

```
sudo apt install -y git
```

## Paso 2. Descargar PIker

```
git clone https://github.com/IkerPlays/PIker.git
cd PIker
```

> **Comprueba:** `ls` muestra, entre otras cosas, `install.sh`, `piker`, `web`, `bin`.

## Paso 3. Instalar

```
sudo ./install.sh
```

El instalador:
- instala los programas que PIker necesita (Chromium, I2C, audio, etc.);
- copia PIker a `/opt/piker`;
- crea `/etc/piker/piker.conf`;
- activa I2C;
- crea los **3 servicios**: `piker` (el panel), `piker-oled` (la pantalla pequeña) y `piker-sensor` (el sensor);
- hace que la pantalla de bienvenida se abra sola al arrancar.

Tarda unos minutos y escribe muchas líneas. Es normal.

> **Antes de seguir, comprueba:** termina con «Listo. Reinicia la Pi…» y **sin** un `Aviso:` o `ERROR` al final. Un aviso sobre `piker-sensor` o `piker-oled` es normal si todavía no conectaste esos cables.

## Paso 4. Poner tu nombre (opcional, pero queda bien)

El saludo de bienvenida usa tu nombre. Con PIker ya instalado, edita:

```
sudo nano /etc/piker/piker.conf
```

Busca esto (o añádelo) y cambia el nombre:

```
[user]
name = Iker
```

Guarda con `Ctrl+O`, `Intro`, y sal con `Ctrl+X`.

## Paso 5. Comprobar los servicios

```
systemctl is-active piker piker-oled piker-sensor
```

Debería decir `active` tres veces. Si el sensor o la OLED dicen `failed` y no has conectado el hardware, **no pasa nada**.

Comprueba que el servidor responde:

```
curl -s http://127.0.0.1:8080/api/estado
```

Debe devolver un texto con `temp_c`, `cpu_pct`…

## Paso 6. Reiniciar

```
sudo reboot
```

Tras reiniciar, tendrás que ver la **pantalla de bienvenida de PIker** y luego el selector de modos. Eso es lo que explica [la página 6](06-Primer-arranque).

## Si algo falla

| Qué pasa | Qué hacer |
|---|---|
| `git: command not found` | `sudo apt install -y git` |
| `Could not resolve host: github.com` | No hay internet. Revisa el Wi-Fi. |
| `install.sh: Permission denied` | Usa `sudo ./install.sh` desde la carpeta `PIker`. |
| El instalador dice `Aviso:` | Lee la línea. Mira [Solución de problemas](Solucion-de-problemas). |
| Un servicio dice `failed` | `journalctl -u piker -n 50` y mira el error. |

Siguiente: [6. Primer arranque y Primeros pasos](06-Primer-arranque)
