# 3. Conectar la pantalla pequeña (OLED)

La pantalla pequeña (128x64, chip SSD1306) se conecta con **4 cables**. Vamos despacio.

![Cableado de la pantalla pequeña a la Pi](img/cableado-oled.svg)

## La tabla que necesitas (guárdala)

| Pin de la pantalla | Color de cable que te propongo | Pin de la Pi | Qué es |
|---|---|---|---|
| `VCC` | Rojo | **Pin 1** | Corriente (3,3 V) |
| `SDA` | Verde | **Pin 3** | Datos |
| `SCL` | Amarillo | **Pin 5** | Reloj |
| `GND` | Marrón o negro | **Pin 6** | Masa (tierra) |

> **No conectes VCC a 5 V** (pines 2 y 4). La pantalla lo aguanta, pero con 3,3 V las señales I2C son seguras para la Pi.

## Parte A. Preparar la pantalla (se puede hacer ya, sin la Pi)

1. **Quita el plástico protector** de la pantalla (una lámina con una pestaña verde). Tira con cuidado.
2. Mira la placa por donde están los 4 pines. Junto a ellos hay letras impresas. De izquierda a derecha suelen ser `GND`, `VCC`, `SCL`, `SDA`. **Léelo en tu placa**: el orden puede cambiar de un modelo a otro.
3. Separa **4 cables Dupont hembra-hembra** de la tira, tirando de las puntas.
4. Enchufa **un extremo** de cada cable en su pin de la pantalla, empujando recto hasta el fondo:
   - rojo en `VCC`
   - verde en `SDA`
   - amarillo en `SCL`
   - marrón en `GND`
5. Comprueba que cada cable abraza **solo una patita** y no roza la de al lado. Tira muy suave de cada uno: no se tiene que salir.

> **Etiquetas (opcional pero muy útil):** pega un trozo de cinta cerca de la otra punta de cada cable y escribe el pin de la Pi: `1`, `3`, `5`, `6`. Así no te líes después. Si no tienes cinta, haz una foto a los cables y guarda la tabla de arriba.

## Parte B. Conectar a la Pi (con la Pi apagada)

1. **Apaga la Pi** desde el menú del escritorio (Apagar) y espera a que se apague del todo.
2. **Desenchufa la fuente.** Este paso no se salta.
3. Gira la Pi con los **puertos USB hacia ti**. Los 40 pines están arriba a la derecha, en dos filas.
4. El **pin 1** es el de la **fila interior** (la más cercana al centro de la placa), arriba del todo. La fila interior tiene los números **impares** (1, 3, 5, 7, 9…) y la exterior los **pares** (2, 4, 6, 8, 10…).
5. Enchufa el otro extremo de cada cable:
   - **rojo** en el pin **1**
   - **verde** en el pin **3**
   - **amarillo** en el pin **5**
   - **marrón** en el pin **6** (fila exterior, a la altura del 5)
6. Empuja recto, sin forzar. Comprueba que no quede ninguna patita doblada ni al aire.

> **Antes de enchufar la fuente, comprueba en voz alta:**
> «Rojo al 1, verde al 3, amarillo al 5, marrón al 6.»
> Y que ningún cable toca otros pines.

## Parte C. Comprobar que la Pi ve la pantalla

1. Enchufa la fuente y espera al escritorio.
2. Abre una terminal y activa I2C (si no lo está):

```
sudo raspi-config nonint do_i2c 0
sudo reboot
```

3. Tras reiniciar, instala la herramienta y mira el bus:

```
sudo apt install -y i2c-tools
sudo i2cdetect -y 1
```

### Qué tienes que ver

Una tabla de huecos con **`3c`** dentro:

```
     0  1  2  3  4  5  6  7  8  9  a  b  c  d  e  f
30: -- -- -- -- -- -- -- -- -- -- -- -- 3c -- -- --
```

> **Antes de seguir, comprueba:** en la tabla aparece `3c`. Esa es la pantalla. (Todavía no se enciende: PIker aún no está instalado.)

## Si no sale 3c

Revisa en este orden:

| # | Qué mirar | Cómo |
|---|---|---|
| 1 | **SDA y SCL cambiados** | Es el fallo más frecuente. Verde en pin 3, amarillo en pin 5. |
| 2 | **Cable mal metido** | Saca y vuelve a empujar cada cable, en los dos extremos. |
| 3 | **VCC o GND mal** | Rojo al pin 1, marrón al pin 6. |
| 4 | **Cable roto por dentro** | Prueba con otro cable Dupont. Pasa más de lo que parece. |
| 5 | **I2C desactivado** | `sudo raspi-config nonint do_i2c 0` y reinicia. |
| 6 | **Otra dirección** | Si sale `3d`, tu pantalla usa esa dirección: en `piker.conf`, sección `[oled]`, pon `address = 0x3D`. |
| 7 | **Pantalla defectuosa** | Si nada de lo anterior funciona, prueba otra pantalla o escríbeme qué sale. |

Si `i2cdetect` dice «No such file or directory» o «Permission denied», mira [Solución de problemas](Solucion-de-problemas).

Siguiente: [4. Conectar el sensor BME280](04-Conectar-el-sensor-BME280) (opcional) o [5. Instalar PIker](05-Instalar-PIker)
