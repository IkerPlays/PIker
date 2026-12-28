# 1. Preparar la microSD

Vamos a grabar el sistema operativo en la tarjeta **con tu configuración ya puesta** (usuario, contraseña, Wi-Fi y SSH), para que la Pi arranque lista.

## Paso 1. Instala Raspberry Pi Imager en tu ordenador

1. Entra en **raspberrypi.com/software** (la página oficial).
2. Descarga **Raspberry Pi Imager** para Windows.
3. Ábrelo e instálalo como cualquier programa.

> **Comprueba:** al abrirlo ves una ventana con los botones «Elegir dispositivo», «Elegir SO» y «Elegir almacenamiento».

## Paso 2. Inserta la microSD en el ordenador

Mete la tarjeta en el lector y el lector en el ordenador.

> **Aviso:** todo lo que haya en la tarjeta **se va a borrar**. Si tiene algo importante, cópialo antes.

## Paso 3. Elige las tres cosas

1. **Elegir dispositivo:** pulsa y elige **Raspberry Pi 5**.
2. **Elegir SO:** pulsa y elige **Raspberry Pi OS (64-bit)**, la que dice «con escritorio» (la recomendada, la primera de la lista).
3. **Elegir almacenamiento:** elige **tu microSD**. Fíjate bien en el tamaño para no elegir otro disco por error (por ejemplo, tu SSD).

Pulsa **Siguiente**.

## Paso 4. Personaliza (el paso que más evita problemas)

Te preguntará si quieres aplicar ajustes de personalización del SO. Pulsa **Editar ajustes** (en las versiones nuevas de Imager aparece como **Personalizar** o va en pantallas sucesivas, con los mismos campos) y rellena:

| Pestaña | Qué poner |
|---|---|
| **Nombre de host** | `piker` (así podrás entrar con `piker.local`). |
| **Usuario y contraseña** | Un nombre de usuario simple, **todo en minúsculas** (por ejemplo `iker`), y una contraseña que **vas a recordar**. Apúntala. |
| **Wi-Fi** | El nombre de tu red y su contraseña. El **país** debe ser `ES`. |
| **Idioma / zona horaria** | Zona `Europe/Madrid` y teclado `es`. |
| **Servicios → Activar SSH** | Marca «Usar autenticación con contraseña». Te permite entrar a la Pi desde tu ordenador. |

Guarda con **Guardar** y después **Sí** para aplicar los ajustes.

> **Importante:** si te equivocas con el nombre de la red Wi-Fi o su contraseña, la Pi arrancará sin internet y tendrás que arreglarlo con teclado y ratón. Revisa dos veces cada letra.

## Paso 5. Graba

1. Pulsa **Sí** cuando pregunte si quieres borrar la tarjeta.
2. Espera a que termine («Escribiendo…» y luego «Verificando…»). Tarda de 5 a 15 minutos.
3. Cuando diga **«Escritura correcta»**, pulsa **Continuar**.
4. Saca la tarjeta con el botón de **Expulsar** de Windows (no la arranques sin más).

> **Antes de seguir, comprueba:** Imager terminó diciendo «Escritura correcta» y expulsaste la tarjeta sin errores.

## Si algo falla

| Qué pasa | Qué hacer |
|---|---|
| Imager dice «No se pudo escribir» | Prueba otro puerto USB o otro lector. Si sigue, la tarjeta puede estar mala: prueba otra. |
| No ves tu tarjeta en la lista | Desconéctala y vuelve a conectarla. Prueba otro lector. |
| La tarjeta aparece con otro tamaño | Es normal: son 1000 MB frente a 1024 MB. Mira que el tamaño se parezca al de tu tarjeta. |

Siguiente: [2. Montar la Pi](02-Montar-la-Pi)
