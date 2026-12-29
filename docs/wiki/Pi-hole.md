# Pi-hole paso a paso (bloqueo de anuncios para toda tu red)

**Qué es:** un programa que corre en tu Pi y actúa como «guía telefónica» de internet (servidor DNS). Cuando un aparato de tu casa pregunta por la dirección de una página de anuncios, Pi-hole contesta «no existe» y el anuncio no carga. Sirve a **todos** los aparatos de tu casa (móvil, tele, portátil…), sin instalar nada en ellos.

**Lo importante antes de empezar**
- Pi-hole solo funciona si **los aparatos preguntan a la Pi**. Para eso la Pi necesita una **IP que no cambie nunca** (paso 1) y tu router tiene que decirle a los aparatos que usen esa IP como DNS (paso 4).
- Si la Pi se apaga, los aparatos que usan Pi-hole se quedan **sin poder abrir páginas** hasta que la enciendas o quites el DNS del router. En el paso 7 está cómo deshacerlo en 1 minuto.
- Es la parte más delicada de la guía. Hazla con calma y con tiempo, no cinco minutos antes de que alguien necesite internet.

## Lo que vas a necesitar

- La Pi con PIker instalado y con internet.
- Acceso al **router** (la cajita del proveedor de internet): su dirección y su contraseña suelen estar en una pegatina por debajo.
- Papel o el móvil para apuntar 3 datos: la **IP** de la Pi, su **MAC** y la dirección del router.

## Paso 1. Darle una IP fija a la Pi

Cada vez que la Pi se conecta, el router le da una IP (por ejemplo `192.168.1.37`). Esa IP puede cambiar. Pi-hole necesita que **siempre sea la misma**. Hay dos formas; usa la **A** si tu router lo permite.

### Primero apunta estos datos (en la terminal de la Pi)

```
hostname -I
```
Sale algo como `192.168.1.37`: es la IP de ahora. Apúntala.

```
ip route | grep default
```
Sale algo como `default via 192.168.1.1 dev wlan0`: `192.168.1.1` es la dirección de tu **router**. Apúntala. Y `wlan0` es la conexión (Wi-Fi). Si usas cable pondrá `eth0`.

```
ip -br link
```
En la línea de `wlan0` (o `eth0`) hay algo como `d8:3a:dd:12:34:56`: es la **MAC** de la Pi. Apúntala.

### Forma A (recomendada): reserva en el router

Es la más segura: la Pi sigue pidiendo IP como siempre, y el router **siempre le da la misma**.

1. Abre el navegador (en tu móvil o portátil) y escribe la dirección del router, por ejemplo `http://192.168.1.1`.
2. Entra con el usuario y la contraseña (suele estar en la pegatina del router).
3. Busca un apartado con un nombre parecido a **«Reserva DHCP»**, **«IP estática»**, **«Asignación de direcciones»**, **«DHCP estático»** o **«Static lease»**. Suele estar en *Red local*, *LAN* o *Avanzado*. Cada marca lo llama distinto.
4. Añade una entrada nueva: la **MAC** de la Pi y la **IP** que quieras darle. Elige una IP **de las que ya usa** o una libre cercana, por ejemplo `192.168.1.37`. Evita las que usan otros aparatos.
5. Guarda. Reinicia la Pi (`sudo reboot`) y comprueba con `hostname -I` que sigue teniendo esa IP.

### Forma B: IP fija configurada en la propia Pi

Úsala si tu router no tiene reserva DHCP.

1. Mira cómo se llama tu conexión:

```
nmcli -t -f NAME,TYPE,DEVICE connection show --active
```
Sale algo como `MiWiFi:802-11-wireless:wlan0`. El nombre (`MiWiFi`) es lo que usarás abajo. Si tiene espacios, ponlo entre comillas.

2. **Elige una IP libre.** Debe ser de tu red (empieza igual que la actual, por ejemplo `192.168.1.`) y **no** estar en el rango que el router reparte solo. Los números bajos (del 2 al 49) o altos (del 200 en adelante) suelen estar libres: por ejemplo `192.168.1.50`. Si dudas, mira el rango DHCP en la configuración del router.

3. Ponla (cambia los datos por los tuyos; `/24` es normal en casas):

```
sudo nmcli connection modify "MiWiFi" ipv4.method manual ipv4.addresses 192.168.1.50/24 ipv4.gateway 192.168.1.1 ipv4.dns "1.1.1.1 9.9.9.9"
sudo nmcli connection up "MiWiFi"
```

4. Comprueba:

```
hostname -I
ping -c 3 google.com
```
Debe salir la IP nueva y responder el ping.

> **Si pierdes la conexión al hacerlo** (por ejemplo, estás conectado por SSH desde Windows), es normal: el SSH se corta porque cambió la IP. Vuelve a entrar con la IP nueva: `ssh iker@192.168.1.50`. Si algo sale mal y no hay forma de entrar, con teclado y pantalla puedes deshacerlo: `sudo nmcli connection modify "MiWiFi" ipv4.method auto` y `sudo nmcli connection up "MiWiFi"`.

> **Comprueba:** tras reiniciar la Pi, `hostname -I` muestra **la misma IP** que elegiste.

## Paso 2. Instalar Pi-hole

1. En la Pi:

```
sudo /opt/piker/bin/piker-pihole-instalar
```

Esto **solo descarga** el instalador oficial a `/root/pihole-install.sh` y te dice qué hacer: no instala nada por sí solo.

2. Revísalo (con `q` sales):

```
sudo less /root/pihole-install.sh
```

3. Ejecútalo tú:

```
sudo bash /root/pihole-install.sh
```

4. Se abre un asistente de texto. Se mueve con las flechas, `Tab` cambia entre opciones, `Espacio` marca y `Intro` acepta. Responde así:

| Pregunta | Qué elegir |
|---|---|
| Aviso de que es un proyecto gratuito y necesita IP fija | Intro (ya la hiciste en el paso 1) |
| Interfaz de red | La de tu conexión: `wlan0` si usas Wi-Fi, `eth0` si usas cable |
| Proveedor DNS ascendente | **Cloudflare** o **Quad9** (cualquiera vale) |
| Listas de bloqueo | Déjala por defecto (StevenBlack) |
| Instalar la interfaz web de administración | **Sí** |
| Registro de consultas | **Sí** |
| Modo de privacidad | El primero (mostrar todo) está bien en casa |

5. Al terminar muestra **la dirección del panel** y **una contraseña**. **Apúntalas.** Si no la ves, cámbiala con:

```
sudo pihole setpassword
```

> **Comprueba:** abre en el navegador `http://IP-DE-LA-PI/admin` (con la IP del paso 1). Debe salir el panel de Pi-hole. Entra con la contraseña.

## Paso 3. Probar que bloquea, ANTES de tocar el router

En la propia Pi:

```
nslookup doubleclick.net 127.0.0.1
```

Debe responder con `0.0.0.0` (o dirección vacía). Eso significa que Pi-hole bloqueó esa página de anuncios.

## Paso 4. Decirle a los aparatos que usen la Pi

### Opción 1: en el router (todos los aparatos de golpe)

1. Entra en el router (como en el paso 1).
2. Busca **«Servidor DNS»**, **«DNS»** o **«DHCP»**, normalmente en *Red local / LAN / DHCP*.
3. En **DNS primario** escribe la **IP de la Pi** (`192.168.1.37` en el ejemplo).
4. En **DNS secundario**: **déjalo vacío**. Si pones uno público (como `8.8.8.8`), los aparatos lo usarán a veces y los anuncios se colarán.
5. Guarda. Los aparatos cogen el cambio al reconectarse (apaga y enciende el Wi-Fi del móvil, o reinicia el portátil).

> Algunos routers de proveedores **no dejan cambiar el DNS**. Si el tuyo no deja, usa la opción 2.

### Opción 2: en un solo aparato (Windows)

1. *Configuración → Red e Internet → Wi-Fi (o Ethernet) → tu red → Propiedades*.
2. *Asignación de servidor DNS → Editar → Manual*.
3. Activa IPv4, y en «DNS preferido» pon la IP de la Pi. Guarda.
4. En el móvil Android: *Wi-Fi → tu red → Editar → Ajustes de IP: Estática* y pones la IP de la Pi en DNS 1 (hay que rellenar también IP y puerta de enlace).

## Paso 5. Comprobar que funciona de verdad

1. En un aparato que ya usa Pi-hole, abre una web con muchos anuncios.
2. En el panel de Pi-hole (`http://IP-DE-LA-PI/admin`) deberían subir **«Total queries»** y **«Queries blocked»**.
3. En Windows puedes comprobarlo con `nslookup doubleclick.net`: debe contestar `0.0.0.0` y mostrar como servidor la IP de la Pi.

## Comprobarlo todo de una vez

En el panel de PIker, pestaña **Pi-hole**, el botón **Comprobar la configuración** revisa por ti: si Pi-hole está instalado, si la IP de la Pi es fija, si el servicio corre y si bloquea una web de anuncios de prueba. Cada fallo trae qué hacer. Lo del router solo se puede comprobar desde otro aparato (te dice cómo).

## Paso 6. Ver las estadísticas en PIker

En la pestaña **Pi-hole** del panel de PIker se ven consultas, bloqueos y porcentaje, y puedes **pausar el bloqueo** 5 minutos o 1 hora si una web no carga.

Con **Pi-hole v6** hay que decirle a PIker la contraseña. Edita:

```
sudo nano /etc/piker/piker.conf
```

y busca (o añade):

```
[pihole]
url = http://127.0.0.1
password = LA_CONTRASEÑA_DE_PIHOLE
```

Guarda (`Ctrl+O`, Intro, `Ctrl+X`) y reinicia PIker: `sudo systemctl restart piker`.

## Paso 7. Si algo va mal (cómo volver atrás en 1 minuto)

| Síntoma | Qué hacer |
|---|---|
| Nadie abre páginas | Entra en el router y **vacía el DNS** (o pon «automático»). Al instante todo vuelve. |
| Una web concreta no carga | En PIker, pestaña Pi-hole → **Pausar 5 minutos**. O en el panel de Pi-hole, *Allowlist*, añade la web. |
| No sale el panel `/admin` | `pihole status` en la Pi; si dice que no corre: `sudo pihole restartdns`. |
| La IP de la Pi cambió | Vuelve al paso 1 (la reserva no quedó guardada). |
| Pi-hole no responde a `nslookup` | `sudo systemctl status pihole-FTL` y `sudo pihole -r` (reparar). |

## Si apagas la Pi a menudo

Pi-hole es útil cuando la Pi está **siempre encendida**. Si la apagas, deja el **DNS secundario del router en una dirección pública** (como `1.1.1.1`): así no te quedas sin internet, aunque algunos anuncios se cuelen. Es un equilibrio: tú eliges.

Volver a: [8. Funciones extra](08-Funciones-extra)
