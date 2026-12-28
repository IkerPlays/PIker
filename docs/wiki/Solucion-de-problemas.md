# Solución de problemas

**Regla número 1:** pestaña **Diagnóstico** del panel. Comprueba todo y dice qué hacer. Si no puedes abrir el panel, usa lo de abajo.

## Comandos que te salvan

| Qué | Comando |
|---|---|
| Estado de los servicios | `systemctl is-active piker piker-oled piker-sensor` |
| Ver los errores de PIker | `journalctl -u piker -n 50 --no-pager` |
| Errores de la mini pantalla | `journalctl -u piker-oled -n 50 --no-pager` |
| Errores del sensor | `journalctl -u piker-sensor -n 50 --no-pager` |
| Aparatos I2C | `sudo i2cdetect -y 1` |
| Reiniciar PIker | `sudo systemctl restart piker` |
| ¿Responde el servidor? | `curl -s http://127.0.0.1:8080/api/estado` |

## Pantalla pequeña

| Síntoma | Causa probable | Arreglo |
|---|---|---|
| `i2cdetect` no muestra `3c` | SDA y SCL cambiados, cable flojo o roto | Verde al pin 3, amarillo al 5. Reenchufa. Prueba otro cable. |
| `i2cdetect`: «No such file or directory» | I2C desactivado | `sudo raspi-config nonint do_i2c 0` y reinicia |
| `i2cdetect`: «Permission denied» | Falta `sudo` o grupo `i2c` | Usa `sudo`. Cierra sesión y entra de nuevo tras instalar. |
| Sale `3c` pero no hay imagen | Servicio parado | `sudo systemctl restart piker-oled` y `journalctl -u piker-oled -n 30` |
| Imagen corrida 2 columnas o basura en el borde | Chip SH1106 | `[oled]` → `chip = sh1106` |
| Imagen del revés | Montada al revés | `[oled]` → `rotate = true` |
| Sale `3d` en vez de `3c` | Otra dirección | `[oled]` → `address = 0x3D` |
| Todo apagado a ciertas horas | Ahorro programado | `[oled]` → `off_from = -1` y `off_to = -1` |

Tras cambiar `/etc/piker/piker.conf`: `sudo systemctl restart piker-oled`.

## Sensor BME280

| Síntoma | Arreglo |
|---|---|
| No aparece `76` | Revisa cables; `CSB` y `SDO` sin conectar; prueba `address = 0x77` |
| No hay humedad | Es un BMP280, no un BME280 |
| Temperatura alta | `[sensor]` → `temp_offset = -2` |
| «Sin datos» en Ambiente | `journalctl -u piker-sensor -n 30` |

## Pantalla grande

| Síntoma | Arreglo |
|---|---|
| Sin señal | Usa HDMI0 (el más cercano al USB-C). Prueba otro cable. |
| El tacto no responde | Falta el cable USB de la pantalla. Prueba otro puerto. |
| El tacto va invertido o desviado | Se calibra en Escritorio → Preferencias → pantalla táctil |
| Aviso de bajo voltaje | Fuente oficial de 27 W |

## No sale la pantalla de PIker

1. Comprueba el servidor: `curl -s http://127.0.0.1:8080/api/estado`. Si no responde: `sudo systemctl restart piker` y `journalctl -u piker -n 50`.
2. Comprueba el autoarranque: debe existir `/etc/xdg/autostart/piker-pantalla.desktop`. Si no, vuelve a ejecutar `sudo ./install.sh`.
3. Abre a mano `http://127.0.0.1:8080/selector` en Chromium.
4. PIker tiene **modo seguro**: si la bienvenida tarda más de 40 s, abre el selector con un aviso. Si Chromium se cae 3 veces, también.

## Instalación

| Síntoma | Arreglo |
|---|---|
| `Could not resolve host` | Sin internet. Revisa Wi-Fi o cable. |
| `E: Unable to locate package` | `sudo apt update` y reintenta |
| Un servicio `failed` | `journalctl -u NOMBRE -n 50` |
| Quedó a medias | Vuelve a ejecutar `sudo ./install.sh` (se puede repetir sin problema) |

## Wi-Fi, audio, cámara

- **Wi-Fi:** pestaña Wi-Fi, o el icono de red del escritorio.
- **Sin sonido:** pestaña Audio, mira la salida elegida. Prueba `speaker-test -t wav -c 2`.
- **Micrófono mudo:** pestaña Audio, entrada. La cámara USB trae su micrófono.
- **Cámara no se ve:** `ls /dev/video*`.

## Nada de esto sirve

Guarda esta salida y pídeme ayuda con ella:

```
systemctl status piker piker-oled piker-sensor --no-pager
journalctl -u piker -n 50 --no-pager
sudo i2cdetect -y 1
```

Siguiente: [Mantenimiento](10-Mantenimiento)
