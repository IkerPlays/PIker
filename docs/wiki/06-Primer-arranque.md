# 6. Primer arranque y Primeros pasos

## Lo que verás al arrancar

1. **Pantalla de bienvenida:** logo del estudio, «Creado por: Iker Santana» y una barra de carga.
2. Un fondo de **burbujas** con un sonido suave.
3. El saludo: **«Bienvenido, Nombre»** la primera vez.
4. El **selector de modos**, con cinco tarjetas: System Zone, Modo Dev, Modo Kiosko, Escritorio y Gaming Mode.

> **Si no ves nada de esto** y te quedas en el escritorio normal: mira [Solución de problemas](Solucion-de-problemas) → «No sale la pantalla de PIker».

## Paso 1. Entrar en System Zone

Toca (o haz clic en) **System Zone**. La tarjeta crece, las demás se apagan y se abre el **panel**.

Como es la primera vez, se abre solo la pestaña **Primeros pasos**.

## Paso 2. La pestaña «Primeros pasos»

Es una lista de 10 pasos. Cada uno se marca solo cuando su comprobación pasa:

| # | Paso | Qué comprueba |
|---|---|---|
| 1 | Servicios de PIker | Que `piker`, `piker-oled` y `piker-sensor` estén en marcha |
| 2 | Fuente de alimentación | Que no haya avisos de bajo voltaje |
| 3 | Bus I2C | Que exista el bus y vea aparatos |
| 4 | Pantalla pequeña (OLED) | Que esté funcionando |
| 5 | Sensor BME280 | Que haya medidas recientes |
| 6 | Wi-Fi | Que estés conectado |
| 7 | Audio y micrófono | Que haya salida y micrófono |
| 8 | IA local | Que Ollama responda (la voz la necesita; se instala con `piker-voz-instalar`) |
| 9 | Pantalla táctil | Que el sistema la vea |
| 10 | Primera copia de seguridad | Que exista al menos una copia |

Cada tarjeta dice **Hecho**, **Pendiente**, **Falla** u **Omitido**:

- **Hecho:** perfecto.
- **Pendiente o Falla:** debajo te explica por qué y qué hacer («Qué hacer: …»). Pulsa **Ir a la pestaña** para ir directamente.
- **Omitir este paso:** para lo que aún no tienes (el sensor, el audio…). Cuenta como hecho hasta que lo quites del omitido.

Pulsa **Volver a comprobar** cuando arregles algo.

## Paso 3. Qué esperar en cada paso (con lo que ya hiciste)

- **Servicios:** `piker-oled` y `piker-sensor` pueden fallar si aún no conectaste esos cables. Es normal.
- **I2C:** si hiciste las páginas 3 y 4, mostrará `3c` y `76`.
- **Pantalla pequeña:** si todo va bien, **la OLED se enciende y muestra la hora**. Va rotando de página cada pocos segundos (reloj, sistema, red, ambiente…).
- **Sensor:** pasa a «Hecho» y verás temperatura, humedad y presión en la pestaña **Ambiente**.

## Paso 4. Hacer la primera copia

Cuando todo esté a tu gusto:

1. Pestaña **Sistema**.
2. Pulsa **Hacer copia ahora**.

Así tendrás una copia de tu configuración para volver atrás si algo se rompe.

## Paso 5. Terminar

Cuando los 10 pasos estén en verde (o omitidos), pulsa **Terminar y no mostrar más**. Podrás volver a la pestaña cuando quieras.

## Qué hacer si la pantalla pequeña no se enciende

1. `sudo i2cdetect -y 1` tiene que mostrar `3c`. Si no, vuelve a [la página 3](03-Conectar-la-pantalla-pequena).
2. Si muestra `3c` pero no hay imagen: mira el registro de la OLED:

```
journalctl -u piker-oled -n 30
```

3. Si la imagen sale **corrida** o con rayas en el borde: tu chip es un SH1106. En `/etc/piker/piker.conf`, sección `[oled]`, pon `chip = sh1106`.
4. Si sale **del revés**: `rotate = true`.
5. Después de cambiar algo: `sudo systemctl restart piker-oled`.

> **Antes de seguir, comprueba:** los pasos que corresponden a tu hardware están en «Hecho» y la pantalla pequeña muestra la hora.

Siguiente: [7. Los modos de PIker](07-Los-modos)
