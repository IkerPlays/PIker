# Conectar tu Windows a la Pi (SSH)

Con esto escribes los comandos de la guía **desde tu portátil Windows**, sin teclado ni ratón en la Pi. Es opcional: si tienes teclado y ratón en la Pi, puedes usar su terminal.

Requisitos: la Pi encendida y en **la misma red Wi-Fi** que tu portátil, y SSH activado (lo marcaste en Imager, página 1).

## Paso 1. Abre la terminal de Windows

1. Pulsa la tecla **Windows**, escribe `terminal` (o `PowerShell`) y ábrela.
2. Windows 10 y 11 ya traen el programa `ssh`. No hay que instalar nada.

## Paso 2. Conéctate

Escribe (cambia `iker` por el usuario que pusiste en Imager):

```
ssh iker@piker.local
```

`piker.local` es el nombre de host que elegiste. Si pusiste otro, usa ese.

1. La primera vez pregunta `Are you sure you want to continue connecting?`. Escribe `yes` y pulsa Intro.
2. Pide la contraseña. **Al escribirla no se ve nada**, ni puntos: es normal. Escríbela y pulsa Intro.
3. Si sale `iker@piker:~ $`, ya estás dentro. Lo que escribas se ejecuta en la Pi.

> **Comprueba:** escribe `hostname` y debe responder `piker`.

## Si no conecta con piker.local

| Síntoma | Arreglo |
|---|---|
| `Could not resolve hostname` | Tu red no resuelve el nombre. Usa la IP (ver abajo). |
| `Connection timed out` | La Pi y el portátil no están en la misma red, o la Pi no arrancó. Espera 2 minutos tras encenderla. |
| `Permission denied` | Usuario o contraseña mal. El usuario va en minúsculas. |
| `Connection refused` | SSH desactivado. Con teclado en la Pi: `sudo raspi-config nonint do_ssh 0`. |

### Encontrar la IP de la Pi

- En la Pi (terminal): `hostname -I`. Sale algo como `192.168.1.35`.
- En el router: la lista de aparatos conectados.

Entonces: `ssh iker@192.168.1.35`.

## Salir

Escribe `exit` y pulsa Intro.

## Copiar archivos entre Windows y la Pi

Desde la terminal de Windows (no desde la Pi):

```
scp C:\Users\TU_USUARIO\Descargas\foto.png iker@piker.local:~/
```

## Ver el panel de PIker desde Windows

El panel solo escucha dentro de la Pi (por seguridad). Para verlo en tu navegador de Windows, abre en una terminal de Windows:

```
ssh -L 8080:127.0.0.1:8080 iker@piker.local
```

y, sin cerrarla, abre `http://127.0.0.1:8080/panel` en tu navegador. Cierra la terminal para dejar de compartirlo.

## Contraseña y seguridad

Usa una contraseña que no uses en otro sitio. No abras el puerto 22 de tu router a internet.

Volver a: [2. Montar la Pi](02-Montar-la-Pi)
