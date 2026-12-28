# 0. Antes de empezar

## Qué necesitas

### Imprescindible (sin esto no se puede)

| Cosa | Notas |
|---|---|
| **Raspberry Pi 5** | Cualquier versión de RAM sirve. |
| **Fuente oficial de 27 W** (USB-C) | Una fuente floja da avisos de «bajo voltaje» y errores raros. Es la causa número uno de problemas. |
| **Tarjeta microSD** de 32 GB o más (mejor 64 GB, clase A2) | De marca conocida. Las baratas fallan mucho. |
| **Lector de tarjetas** para tu ordenador | Para grabar la microSD. Puede ser un adaptador USB o el del portátil. |
| **Pantalla** | La táctil que compraste, con su cable micro-HDMI a HDMI y su cable USB para el tacto. |
| **Teclado y ratón** | Solo para la instalación. Después puedes usar la pantalla táctil. |
| **Conexión a internet** | Wi-Fi o cable. Hace falta para instalar. |
| **Un ordenador** (tu portátil Windows vale) | Para preparar la microSD. |

### Para la pantalla pequeña y el sensor

| Cosa | Notas |
|---|---|
| **Pantalla OLED 0,96" 128x64 I2C** (la HiLetgo, chip SSD1306) | Con los 4 pines ya soldados. |
| **4 cables Dupont hembra-hembra** | Los **dos extremos con agujero**. Si los tuyos tienen una patita metálica en una punta, no sirven (ver más abajo). |
| **Sensor BME280** (opcional) | Con los pines soldados. Comparte los mismos cables que la OLED. |

### Opcional

Cámara, micrófono/altavoz USB, SSD con caja USB, hub USB. Se explican en [Funciones extra](08-Funciones-extra).

## Cómo reconocer un cable Dupont hembra-hembra

Mira las puntas del cable:

- **Hembra:** una carcasa de plástico negra con un **agujero cuadrado**. Se enchufa sobre una patita.
- **Macho:** una **patita metálica** que sobresale.

Para unir la pantalla (que tiene patitas) con la Pi (que tiene patitas) necesitas cables con **agujero en las dos puntas**. Los cables de tira de colores con carcasa negra en los dos lados suelen ser los correctos.

## Qué herramientas te harán la vida fácil

- Cinta de papel y un bolígrafo para etiquetar cables.
- Una mesa despejada, con luz.
- Un vaso o cajita para los tornillos y piezas pequeñas.

## Cuánto tiempo necesitas

Cuenta **una tarde tranquila** (unas 2 horas) la primera vez. No hay prisa: lo único que no puedes hacer es conectar cables con la Pi encendida.

## Normas de oro (léelas, te ahorran disgustos)

1. **Apaga y desenchufa** la Pi antes de tocar cables de la pantalla pequeña o del sensor.
2. **No toques** los pines dorados de la Pi con las manos mojadas ni con metales.
3. **Fuente oficial de 27 W.** Siempre.
4. **No arranques la Pi con la microSD a medio grabar.** Expúlsala bien en el ordenador antes de sacarla.
5. Después de cada página, haz su **comprobación**. Si falla, para.

> **Antes de seguir, comprueba:** tienes la Pi, la fuente de 27 W, la microSD, un lector, la pantalla con sus cables, teclado y ratón.

Siguiente: [1. Preparar la microSD](01-Preparar-la-microSD)
