# Jugar desde tu PC en la Pi (Sunshine y Moonlight)

La Pi 5 es ARM y **Steam no corre de forma nativa en ella**. La solución es dejar que tu PC haga el trabajo y **ver su imagen en la Pi**, con mando y teclado, como si estuvieras delante. Hace falta una pieza en cada lado:

| Dónde | Programa | Qué hace |
|---|---|---|
| **Tu PC** (donde están Steam y los juegos) | **Sunshine** (servidor) | Envía la imagen del PC |
| **La Pi** | **Moonlight** (cliente) | Muestra la imagen y devuelve mando y teclado |

> El cliente (Moonlight) va en la Pi y el servidor (Sunshine) en el PC. Si los pones al revés, no funciona.

## Qué necesitas

- Tu PC con Windows, encendido y con los juegos instalados.
- La Pi con PIker. El PC y la Pi en **la misma red**. Lo mejor es la Pi por **cable** y el PC por cable o Wi-Fi de 5 GHz.
- Un mando o el teclado y ratón en la Pi.
- Repos oficiales (comprueba que el enlace es el oficial antes de descargar nada):
  - Sunshine: `https://github.com/SunshineStream/Sunshine` (antes `LizardByte/Sunshine`: el nombre antiguo redirige al nuevo).
  - Moonlight: `https://github.com/moonlight-stream/moonlight-qt`.

## Paso 1. Instalar Sunshine en el PC

1. Abre el repo de Sunshine, entra en **Releases** y descarga el instalador de **Windows**.
2. Ejecútalo y acepta los pasos normales.
3. Cuando termine, abre en el navegador del PC: `https://localhost:47990`.
4. El navegador avisa de que la conexión no es privada (es un certificado propio). Continúa.
5. Crea un **usuario y contraseña** de Sunshine. Apúntalos.

> **Comprueba:** ves el panel de Sunshine con sus pestañas (Aplicaciones, PIN…).

## Paso 2. Instalar Moonlight en la Pi

No hace falta buscar el repo: PIker lo instala. En la Pi:

```
sudo /opt/piker/bin/piker-gaming-instalar
```

Instala RetroArch, SuperTuxKart, Minetest y **Moonlight** (por Flatpak). Si una falla, las demás siguen.

> **Comprueba:** en la pestaña **Juegos** del panel de PIker aparece Moonlight como instalado.

## Paso 3. Emparejar

1. Deja el PC encendido con Sunshine abierto.
2. En la Pi abre **Moonlight** desde el menú de aplicaciones o desde Gaming Mode.
3. Debería salir tu PC en la lista. Si no sale, pulsa **+** y escribe su IP.
   - Para saber la IP del PC: en Windows, abre `cmd` y escribe `ipconfig`; busca «Dirección IPv4».
4. Pulsa sobre tu PC. Moonlight muestra un **PIN de 4 cifras**.
5. En el PC, en `https://localhost:47990`, abre la pestaña **PIN**, escríbelo y pulsa **Enviar**.

> **Comprueba:** en Moonlight tu PC ya no pide PIN y se ve su lista de aplicaciones.

## Paso 4. Jugar

1. En Moonlight, entra en tu PC y elige **Steam Big Picture** (o **Desktop**).
2. Se abre el PC en la pantalla de la Pi.
3. Para salir sin cerrar el juego: en Moonlight, `Ctrl+Alt+Shift+Q` cierra la sesión.

## Si no va

| Síntoma | Qué mirar |
|---|---|
| Moonlight no ve el PC | Misma red; IP escrita a mano; cortafuegos de Windows (Sunshine debe estar permitido en redes privadas). |
| PIN no funciona | Escribe rápido (caduca) y abre la pestaña **PIN** de Sunshine, no otra. |
| Imagen con tirones | Pon la Pi por cable. En Moonlight baja la resolución o la tasa (por ejemplo 720p a 60 fps). |
| Sin sonido | Comprueba la salida en la pestaña **Audio** de PIker. |
| El mando no responde | Conéctalo a la Pi antes de abrir Moonlight. |
| Pantalla negra al empezar | Cierra la sesión y reinicia Sunshine en el PC. |

## Seguridad

- **No abras puertos del router** para esto. Sunshine y Moonlight están pensados para la red de casa.
- Usa una contraseña de Sunshine que no uses en otro sitio.
- Desde fuera de casa se puede usar una VPN; no lo explico aquí porque no lo hemos probado.

Nada de esto se ha probado todavía con una Pi real.

Volver a: [8. Funciones extra](08-Funciones-extra)
