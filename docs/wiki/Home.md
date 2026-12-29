# PIker: guía completa paso a paso

Esta guía te lleva desde la caja cerrada hasta tener PIker funcionando en tu Raspberry Pi 5, **sin saltarte nada y sin sorpresas**. Está pensada para alguien que nunca ha hecho esto.

> **Importante, sé honesto contigo mismo:** PIker se ha probado con tests automáticos y en un navegador de pruebas, pero **todavía no en una Raspberry Pi real**. Por eso esta guía incluye una comprobación después de cada paso y una página de soluciones. Si algo no sale como dice la guía, para y mira [Solución de problemas](Solucion-de-problemas) antes de seguir.

## Cómo usar esta guía

1. Sigue las páginas **en orden**. Cada una termina con una caja **«Antes de seguir, comprueba»**. Si no se cumple, no sigas.
2. Lo que ves en `este formato` son comandos que copias y pegas en la terminal de la Pi.
3. **Nunca conectes ni desconectes cables con la Pi encendida**, salvo los USB.

## Índice

| # | Página | Tiempo | Qué consigues |
|---|---|---|---|
| 0 | [Antes de empezar](00-Antes-de-empezar) | 10 min | Saber qué necesitas y tenerlo todo a mano |
| 1 | [Preparar la microSD](01-Preparar-la-microSD) | 20 min | Una tarjeta con Raspberry Pi OS ya configurada |
| 2 | [Montar la Pi](02-Montar-la-Pi) | 15 min | La Pi arrancando con pantalla, teclado y red |
| 2b | [Conectar tu Windows a la Pi (SSH)](Conectar-desde-Windows) | 5 min | Escribir los comandos desde tu portátil |
| 3 | [Conectar la pantalla pequeña](03-Conectar-la-pantalla-pequena) | 15 min | La OLED cableada y vista por la Pi (`3c`) |
| 4 | [Conectar el sensor BME280](04-Conectar-el-sensor-BME280) | 15 min | Temperatura, humedad y presión (`76`) |
| 5 | [Instalar PIker](05-Instalar-PIker) | 15 min | PIker instalado y sus 3 servicios en marcha |
| 6 | [Primer arranque y Primeros pasos](06-Primer-arranque) | 15 min | Todo comprobado en el panel |
| 7 | [Los modos de PIker](07-Los-modos) | 10 min | Saber moverte entre System Zone, Kiosko, Dev, Escritorio y Gaming |
| 8 | [Funciones extra](08-Funciones-extra) | a tu ritmo | Voz, chat con IA, música, Pi-hole, actualizaciones, apps (Discord)... |
| 8a | [Pi-hole paso a paso](Pi-hole) | 30 min | Bloquear anuncios en toda tu red (IP fija, router, pruebas) |
| 8b | [Disco SSD paso a paso](Disco-SSD) | 20 min | Formatear y montar un SSD por USB sin riesgo |
| 8c | [Jugar desde tu PC (Sunshine y Moonlight)](Jugar-desde-tu-PC) | 20 min | Tus juegos de Steam en la Pi |
| 9 | [Solución de problemas](Solucion-de-problemas) | cuando haga falta | Qué hacer si algo falla |
| 10 | [Mantenimiento](10-Mantenimiento) | cuando haga falta | Actualizar, copias, desinstalar |
| 11 | [Glosario](Glosario) | consulta | Qué significa cada palabra rara |

## Lo más importante en 30 segundos

- Pantalla pequeña: **4 cables**: `VCC` al pin 1, `SDA` al pin 3, `SCL` al pin 5, `GND` al pin 6.
- Instalar PIker: `git clone`, `cd PIker`, `sudo ./install.sh`, `sudo reboot`.
- Si algo no va: pestaña **Diagnóstico** del panel, y la página [Solución de problemas](Solucion-de-problemas).
