# Disco SSD por USB paso a paso

**Para qué sirve:** un disco extra para guardar copias, música y vídeos sin llenar la microSD. **La Pi sigue arrancando de la microSD**; el SSD es solo para datos.

> **Formatear BORRA TODO lo que haya en el disco.** Si tiene fotos o archivos tuyos, cópialos antes a otro sitio. PIker nunca formatea nada sin que escribas el nombre del disco y la palabra `BORRAR`.

> Esto no se ha probado todavía en una Pi real.

## Lo que necesitas

- Un SSD (o disco duro) con su **caja o adaptador USB**. Un SSD M.2 o SATA suelto no se puede enchufar a la Pi sin ella.
- Un puerto **USB 3** de la Pi (los **azules**).
- La **fuente oficial de 27 W**. Con una fuente floja el disco se desconecta solo.
- Un SSD con alimentación por USB; si es un disco duro grande con su propio cable de corriente, enchúfalo también.

## Paso 1. Enchufarlo y comprobar que la Pi lo ve

1. Conecta el disco al puerto azul. Espera 10 segundos.
2. En la terminal de la Pi:

```
lsblk
```

Sale una tabla. Busca un disco que **no** sea el de la microSD. La microSD se llama `mmcblk0` (con `mmcblk0p1`, `mmcblk0p2` debajo). Tu SSD se llamará `sda` (y `sda1` debajo, si ya tenía una partición).

```
NAME        SIZE TYPE MOUNTPOINTS
sda       238.5G disk
└─sda1    238.5G part /media/iker/Datos
mmcblk0    59.5G disk
├─mmcblk0p1  512M part /boot/firmware
└─mmcblk0p2 59.0G part /
```

Aquí el SSD es `sda` (238 GB), y la microSD es `mmcblk0`. **Reconócelo por el tamaño**: si compraste uno de 256 GB, saldrá cerca de 238 GB.

> Si **no aparece**: prueba otro puerto azul, otro cable, y comprueba la fuente de 27 W. Mira `dmesg | tail -20` por si indica un error.

## Paso 2. Formatear (elige UNA forma)

### Forma A (recomendada): el asistente de PIker

Es la más segura: no te deja elegir la microSD ni un disco con el sistema, y te pide confirmar dos veces.

1. Mira primero qué ve (no toca nada):

```
sudo /opt/piker/bin/piker-ssd-preparar --lista
```

2. Ejecuta el asistente:

```
sudo /opt/piker/bin/piker-ssd-preparar
```

3. Te muestra los discos externos numerados. Escribe el **número** del tuyo.
4. Escribe el nombre exacto del disco (por ejemplo `/dev/sda`) y después `BORRAR`.
5. Hace por ti: desmonta, borra la tabla, crea una partición, la formatea en **ext4** con la etiqueta `PIKER-SSD`, la monta en **`/mnt/ssd`**, la deja **fija en `/etc/fstab`** (se monta sola en cada arranque) y crea las carpetas `Música`, `Videos`, `Copias` y `Datos`.

> **Comprueba:** `df -h /mnt/ssd` muestra el tamaño del SSD, y `ls /mnt/ssd` muestra las carpetas.

### Forma B: con ventanas (si ya estás en el escritorio)

1. Abre el menú → *Accesorios* → **Discos** (`gnome-disks`; si no está: `sudo apt install gnome-disk-utility`).
2. Elige tu SSD en la lista de la izquierda (mira el **tamaño**).
3. Pulsa el botón de los tres puntos → **Formatear disco…** → *Borrado: no sobrescribir*, *Partición: Compatible con todos los sistemas… o GPT*.
4. Pulsa **+** para crear la partición: todo el espacio, tipo **Ext4**, nombre `PIKER-SSD`.
5. Pulsa ▶ (montar). Se monta en `/media/iker/PIKER-SSD`.

Para usarlo desde PIker, usa esa ruta en la configuración (más abajo) en vez de `/mnt/ssd`.

### Forma C: a mano con comandos

Solo si sabes lo que haces. **Cambia `sda` por tu disco**; equivocarte puede borrar la microSD.

```
sudo umount /dev/sda1
sudo wipefs -a /dev/sda
sudo parted -s /dev/sda mklabel gpt mkpart datos ext4 1MiB 100%
sudo mkfs.ext4 -L PIKER-SSD /dev/sda1
sudo mkdir -p /mnt/ssd
sudo mount /dev/sda1 /mnt/ssd
```

Para que se monte solo en cada arranque, apunta su **UUID**:

```
sudo blkid /dev/sda1
```

Copia el valor de `UUID="…"` y añade al final de `/etc/fstab` (con `sudo nano /etc/fstab`):

```
UUID=EL-UUID-QUE-COPIASTE /mnt/ssd ext4 defaults,nofail,noatime,x-systemd.device-timeout=10 0 2
```

`nofail` es importante: si un día el SSD no está conectado, **la Pi arranca igualmente**.

## ¿ext4, exFAT o NTFS?

| Formato | Cuándo |
|---|---|
| **ext4** | Solo usarás el disco en la Pi (o en Linux). Es el más estable. **Es lo que hace el asistente.** |
| **exFAT** | Quieres enchufarlo también en Windows y Mac sin programas extra. No guarda permisos de Linux. |
| **NTFS** | Ya lo tienes en NTFS con datos y solo quieres leerlo. Lento y menos fiable para escribir en la Pi. |

Windows **no lee ext4** sin programas extra. Si lo vas a mover entre Windows y la Pi, usa exFAT.

## Paso 3. Usar el SSD con PIker

Edita `sudo nano /etc/piker/piker.conf` y añade las rutas que quieras:

```
[backup]
dir = /mnt/ssd/Copias

[musica]
carpetas = /mnt/ssd/Música
```

Guarda (`Ctrl+O`, Intro, `Ctrl+X`) y reinicia PIker: `sudo systemctl restart piker`. A partir de ahí las copias de seguridad van al SSD y la app **Música** encuentra tu música ahí.

Si el SSD está en `/mnt/ssd/Música`, las canciones aparecen en la app Música sin hacer nada más (también busca en `/mnt/*/Música`).

## Ver el espacio libre

En el panel, pestaña **Tarjeta SD**, arriba aparece **Espacio en disco** con una barra por cada disco (la microSD, el SSD y las memorias USB). Si un disco pasa del 90 % se pone en rojo, y si el SSD está en `/etc/fstab` pero no está conectado, te avisa.

## Paso 4. Quitarlo de forma segura

Nunca lo desenchufes mientras se escribe. Antes:

```
sudo umount /mnt/ssd
```

o desde la pestaña **Tarjeta SD** (expulsar). Cuando no haya error, ya puedes desenchufar.

## Si algo falla

| Síntoma | Qué hacer |
|---|---|
| `lsblk` no muestra el disco | Otro puerto azul, otro cable, fuente de 27 W. `dmesg | tail -20`. |
| «Falló parted/mkfs» | El disco está en uso: `sudo umount /dev/sda1`, ciérralo y repite. |
| El disco se desconecta solo | Fuente floja o cable malo. Prueba con la fuente oficial. |
| No se monta al arrancar | Revisa la línea de `/etc/fstab` (UUID bien copiado). Prueba `sudo mount -a`: debe salir sin errores. |
| La Pi tarda en arrancar con el SSD enchufado | Normal unos segundos; `x-systemd.device-timeout=10` limita la espera. |
| Me equivoqué en `/etc/fstab` y no arranca | El asistente guarda una copia como `/etc/fstab.piker-…`: con la microSD en otro PC, restáurala. Por eso se pone siempre `nofail`. |

Volver a: [8. Funciones extra](08-Funciones-extra)
