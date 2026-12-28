# 2. Montar la Pi

Vamos a conectar todo lo grande (pantalla, teclado, red, fuente) y comprobar que la Pi arranca **antes** de tocar la pantalla pequeña.

> Esta página no usa los cables Dupont. Esos van en las páginas 3 y 4, con la Pi apagada.

## Paso 1. Pon la microSD en la Pi

1. Gira la Pi y busca la **ranura de la microSD**, en la parte de abajo, en un lateral.
2. Mete la tarjeta con las **patitas doradas mirando hacia la Pi** y empuja suavemente hasta que haga «clic».

## Paso 2. Conecta la pantalla

1. Conecta el **cable micro-HDMI a HDMI**: el extremo micro en el puerto **HDMI0** de la Pi (el más cercano al USB-C de la fuente) y el otro en la pantalla.
2. Conecta el **cable USB de la pantalla táctil** a un puerto USB de la Pi. Es el que da el tacto; sin él, la pantalla se ve pero no responde.
3. Si tu pantalla necesita alimentación propia, conéctala también.

## Paso 3. Teclado y ratón

Conéctalos a los puertos USB. Para la instalación te harán falta.

## Paso 4. Red

- Si usas **Wi-Fi**, ya lo configuraste en Imager. Nada más que hacer.
- Si prefieres **cable**, enchúfalo al puerto Ethernet.

## Paso 5. Enciende

Conecta **al final** la **fuente de 27 W** al puerto USB-C de la Pi.

## Qué debes ver

1. Una pantalla negra con letras (arranque) y la frambuesa de Raspberry Pi.
2. Unos minutos después, el **escritorio de Raspberry Pi OS** (la primera vez tarda más porque se prepara el sistema).
3. Si aparece un aviso de bajo voltaje, la fuente no da lo suficiente: usa la de 27 W.

> **Antes de seguir, comprueba:**
> - Ves el escritorio de Raspberry Pi OS.
> - El teclado y el ratón funcionan.
> - Si tocas la pantalla, el puntero se mueve.
> - Tienes internet: abre el navegador y carga una página.

## Paso 6. Abre una terminal

Pulsa el icono de la terminal (una pantalla negra con `>_`) en la barra de arriba. Todos los comandos de esta guía se escriben ahí.

Copia y pega con `Ctrl+Shift+C` y `Ctrl+Shift+V`.

> **¿Prefieres escribir desde tu portátil Windows?** Mira [Conectar tu Windows a la Pi (SSH)](Conectar-desde-Windows). Los comandos de la guía son los mismos.

## Paso 7. Actualiza el sistema

En la terminal:

```
sudo apt update
sudo apt full-upgrade -y
```

Tarda varios minutos. Cuando acabe:

```
sudo reboot
```

> **Antes de seguir, comprueba:** tras reiniciar, vuelves a ver el escritorio.

## Si algo falla

| Qué pasa | Qué hacer |
|---|---|
| Pantalla negra y sin señal | Prueba el otro puerto micro-HDMI (HDMI0 es el más cercano al USB-C). Comprueba el cable. |
| El tacto no responde | Falta el cable USB de la pantalla táctil, o está en un puerto que no da corriente. Prueba otro puerto. |
| No hay internet por Wi-Fi | Haz clic en el icono de red de la barra superior y elige tu red. |
| Aviso de bajo voltaje | Cambia a la fuente de 27 W. |

Siguiente: [3. Conectar la pantalla pequeña](03-Conectar-la-pantalla-pequena)
