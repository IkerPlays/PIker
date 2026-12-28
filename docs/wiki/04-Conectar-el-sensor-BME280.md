# 4. Conectar el sensor BME280 (opcional)

El BME280 mide **temperatura, humedad y presión**. Usa **los mismos 4 pines** que la pantalla pequeña: los dos hablan por I2C y comparten el bus sin molestarse, porque cada uno tiene su propia dirección (la pantalla `3c`, el sensor `76` o `77`).

> Si todavía no tienes el sensor, **sáltate esta página**. Podrás volver a ella cuando llegue, y en **Primeros pasos** puedes omitir el paso del sensor.

## Antes de nada: ¿es BME280 de verdad?

Algunos módulos baratos son **BMP280** (miden temperatura y presión, pero **no humedad**) y se venden como BME280. Miras el chip: el BME280 original suele tener una caja metálica cuadrada con 8 patitas. Si tu sensor no da humedad, es un BMP280.

## Cómo se conecta

Los pines del sensor se llaman `VIN` (o `VCC`), `GND`, `SCL` y `SDA`. Algunos módulos traen también `CSB` y `SDO`: **déjalos sin conectar**.

| Pin del sensor | Pin de la Pi | Es el mismo que la pantalla |
|---|---|---|
| `VIN` / `VCC` | **Pin 1** (3,3 V) | Sí |
| `SDA` | **Pin 3** | Sí |
| `SCL` | **Pin 5** | Sí |
| `GND` | **Pin 6** | Sí |

### Cómo juntar dos cables en el mismo pin

Cada pin de la Pi solo admite **un cable**. Hay tres formas de compartir:

1. **Usar otros pines de la Pi que son el mismo:** `3,3 V` también está en el pin 17, y `GND` en los pines 9, 14, 20, 25, 30, 34 y 39. Así el sensor puede ir en el pin 17 (3,3 V) y el pin 9 (GND).
2. **Usar una placa de pruebas (breadboard)**, que reparte los cuatro cables.
3. **Apilar:** enchufar un segundo cable sobre el mismo pin con un adaptador.

Para SDA (pin 3) y SCL (pin 5) no hay pines alternativos «fáciles»: lo normal es usar una placa de pruebas o una regleta. Si no tienes, **conecta primero solo la pantalla** y el sensor cuando tengas cómo repartir los cables.

## Pasos (con la Pi apagada y desenchufada)

1. Apaga la Pi y desenchufa la fuente.
2. Conecta el sensor como en la tabla.
3. Comprueba que no hay cables cruzados.
4. Enciende y mira el bus:

```
sudo i2cdetect -y 1
```

> **Antes de seguir, comprueba:** aparecen **`3c`** (pantalla) y **`76`** (o `77`) (sensor).

## Si no aparece el 76

| Qué mirar | Cómo |
|---|---|
| Cables mal | Revisa SDA y SCL, y que `CSB`/`SDO` no estén conectados a nada. |
| Dirección | Si sale `77`, en `piker.conf`, sección `[sensor]`, pon `address = 0x77`. |
| Soldaduras | Mira que las soldaduras sean brillantes y no hagan puente entre pines. |
| Sensor equivocado | Si el chip es un BMP280, funcionará la temperatura y la presión, no la humedad. |

## Temperatura más alta de lo real

El sensor está cerca de la Pi, que calienta. Si marca de más, en `piker.conf`, `[sensor]`, pon `temp_offset = -2` (o lo que corresponda) y reinicia PIker.

Siguiente: [5. Instalar PIker](05-Instalar-PIker)
