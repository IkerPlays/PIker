# PIker: lista de compra

Estado de cada pieza. «Sin verificar» significa que no he podido leer la ficha del vendedor.

## Para comprar

| Pieza | Modelo | Precio visto | Estado |
|---|---|---|---|
| Sensor temperatura, humedad y presión | diymore BME280, 2 uds (I2C/SPI, 1,8-5 V, dirección 0x76) | 17,99 EUR | Elegido. 4,2/5 con 152 valoraciones. Mirar en las fotos que los pines vengan soldados |
| Lector SD/microSD | DSRKE, https://www.amazon.es/dp/B0FSZVJFNZ | sin ver | Elegido por el usuario. Sin verificar |
| Adaptador de audio con jack | MOGOOD, https://www.amazon.es/dp/B0H8YR1KZC | sin ver | Elegido por el usuario. Sin verificar: comprobar entrada de micro (TRRS) y USB-A/USB-C |

| SSD NVMe 256 GB (M.2 2280) | Silicon Power SP256GBP34A60M28AY, https://www.amazon.es/-/en/Silicon-Power-256GB-Gen3x4-SP256GBP34A60M28AY/dp/B0GQT6YNGP | 54,99 EUR | Elegido. PCIe Gen3 x4, 2.100/1.200 MB/s, 150 TBW, sin DRAM, M-Key. 4,6/5 con 103 valoraciones. Vende SP Europe. Alternativas de marca fiable: WD Blue SN580 250 GB; barata: Kingspec 256 GB |
| Caja USB para SSD M.2 | SSK SHE-C325 PRO (RTL9210B), https://www.amazon.es/SSK-Carcasa-Disco-Externo-Aluminio/dp/B07MNFH1PX | 21,99 EUR | Elegida. UASP y TRIM, alimentada por USB, NVMe y SATA M.2 (2242/2260/2280), cables USB-C y USB-A, 4,6/5 con 27.599 valoraciones. Usar el cable USB-A en un puerto azul de la Pi, sin hub |

## Pendiente de elegir

- Una microSD buena de marca (A2, 64 GB o más). Para la Pi sola; sin SSD por ahora.
- Fuente oficial de 27 W para la Pi 5.


## Descartado

| Pieza | Motivo |
|---|---|
| M.2 HAT+ y SSD oficial Raspberry Pi 2230 | No llegan al domicilio del usuario. Se sustituye por SSD por USB |
| fanxiang S500 Pro 256 GB (B0B55SWRCY) | Era 2280 y no cabía en la M.2 HAT+. Con una caja USB sí valdría: se puede recuperar |
| PNY CS1030 250 GB (B08W31HYVC) | Era 2280 y no cabía en la M.2 HAT+. Con una caja USB sí valdría: se puede recuperar |
| BME280 Cenei, 2 uds (B0F7RBDK8J) | 0 opiniones y ficha con texto dudoso: no se puede asegurar que sea BME280 y no BMP280 |

## Ya comprado

Cámara con micro, pantalla táctil, pantalla pequeña auxiliar (en camino), hub, cables Dupont, cable micro-HDMI a HDMI.
Faltan los modelos exactos de táctil, pantallita, hub y cámara.

## Decisiones

- SSD por USB para pruebas (Silicon Power 256 GB en caja SSK). PIker sigue arrancando desde la microSD; el SSD sirve para datos y copias.
- Problemas conocidos del SSD por USB: la Pi 5 llega a unos 400 MB/s; hace falta la fuente de 27 W; sin DRAM puede ir algo más lento con muchos archivos pequeños; se calienta (usar la almohadilla térmica); conectar directo a un puerto azul y expulsar desde el panel antes de desconectar.
- No habrá modo Reposo/espera: solo apagado normal.
