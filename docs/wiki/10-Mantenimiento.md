# 10. Mantenimiento

## Copias de seguridad

- Pestaña **Sistema** → **Hacer copia ahora**. Guarda tu configuración.
- Cada copia se puede **descargar**, **restaurar** o **borrar**. Al restaurar, PIker hace antes una copia de seguridad de lo actual.
- Haz una copia **antes de cambiar nada importante**.

## Actualizar PIker

Desde el panel, pestaña **Sistema**:

1. **Buscar novedades**: muestra qué cambia.
2. **Actualizar ahora**: hace copia, actualiza y reinicia PIker.
3. Si algo sale mal: **Volver a la versión anterior**.

Desde la terminal:

```
cd ~/PIker
git pull
sudo ./install.sh
sudo reboot
```

## Actualizar la Pi

```
sudo apt update && sudo apt full-upgrade -y
sudo reboot
```

Haz una copia antes.

## Apagar bien

Usa **Apagar** del menú o de la pestaña Sistema, y espera a que la luz verde deje de parpadear antes de quitar la corriente. Cortar la luz sin apagar puede estropear la microSD.

## Desinstalar

```
cd ~/PIker
sudo ./install.sh --quitar
```

Quita PIker pero **conserva** `/etc/piker` (tu configuración) y `/var/lib/piker` (tus datos).

Siguiente: [Glosario](Glosario)
