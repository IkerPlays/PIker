#!/usr/bin/env bash
# Instala PIker en Raspberry Pi OS (Bookworm, con escritorio). Ejecutar desde la carpeta del repositorio:
#   sudo ./install.sh            instala o actualiza
#   sudo ./install.sh --quitar   desinstala (no borra /etc/piker ni /var/lib/piker)
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Ejecuta con sudo: sudo ./install.sh" >&2; exit 1; }
DESTINO=/opt/piker
SERVICIOS=(piker piker-oled piker-sensor)
USUARIO="${SUDO_USER:-}"
AQUI="$(cd "$(dirname "$0")" && pwd)"

if [ "${1:-}" = "--quitar" ]; then
  for s in "${SERVICIOS[@]}"; do systemctl disable --now "$s.service" 2>/dev/null || true; rm -f "/etc/systemd/system/$s.service"; done
  systemctl daemon-reload
  rm -rf /etc/systemd/system/piker.service.d
  rm -f /etc/xdg/autostart/piker-pantalla.desktop /usr/share/applications/piker-panel.desktop /usr/share/applications/piker-selector.desktop
  [ -n "$USUARIO" ] && rm -f "/home/$USUARIO/Desktop/piker-selector.desktop" || true
  rm -rf "$DESTINO"
  echo "PIker desinstalado. Se conservan /etc/piker y /var/lib/piker (tu configuracion y tus datos)."
  exit 0
fi

echo "==> Paquetes"
apt-get update -qq
apt-get install -y python3 python3-pil python3-smbus i2c-tools udisks2 pipewire-pulse alsa-utils brightnessctl network-manager bluez curl git grim scrot espeak-ng pipewire-alsa playerctl fswebcam
command -v chromium-browser >/dev/null || command -v chromium >/dev/null || apt-get install -y chromium-browser || apt-get install -y chromium

echo "==> Archivos en $DESTINO"
mkdir -p "$DESTINO"
cp -r "$AQUI/piker" "$AQUI/web" "$AQUI/bin" "$DESTINO/"
[ -d "$AQUI/.git" ] && cp -r "$AQUI/.git" "$DESTINO/" || true      # para poder actualizar desde el panel
chmod +x "$DESTINO"/bin/*

echo "==> Configuracion"
mkdir -p /etc/piker
[ -f /etc/piker/piker.conf ] || cp "$AQUI/config/piker.conf.example" /etc/piker/piker.conf

echo "==> I2C (pantalla pequeña y sensor)"
if command -v raspi-config >/dev/null; then raspi-config nonint do_i2c 0 || echo "No pude activar I2C: hazlo con sudo raspi-config"; fi
[ -n "$USUARIO" ] && usermod -aG i2c,video,audio "$USUARIO" || true

echo "==> Audio del servidor"
# El servidor corre como root pero el sonido es de tu sesion: le decimos donde esta (si no, pactl y arecord no lo encuentran)
if [ -n "$USUARIO" ]; then
  UID_USUARIO="$(id -u "$USUARIO")"
  mkdir -p /etc/systemd/system/piker.service.d
  cat > /etc/systemd/system/piker.service.d/audio.conf <<ENDSRV
[Service]
Environment=XDG_RUNTIME_DIR=/run/user/$UID_USUARIO
Environment=PULSE_SERVER=unix:/run/user/$UID_USUARIO/pulse/native
Environment=DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$UID_USUARIO/bus
ProtectHome=read-only
ENDSRV
fi

echo "==> Servicios"
for s in "${SERVICIOS[@]}"; do cp "$AQUI/systemd/$s.service" /etc/systemd/system/; done
systemctl daemon-reload
for s in "${SERVICIOS[@]}"; do systemctl enable --now "$s.service" || echo "Aviso: $s no arranco (mira: journalctl -u $s)"; done

echo "==> Escritorio"
install -Dm644 "$AQUI/config/piker-pantalla.desktop" /etc/xdg/autostart/piker-pantalla.desktop
install -Dm644 "$AQUI/config/piker-panel.desktop" /usr/share/applications/piker-panel.desktop
install -Dm644 "$AQUI/config/piker-selector.desktop" /usr/share/applications/piker-selector.desktop
if [ -n "$USUARIO" ] && [ -d "/home/$USUARIO/Desktop" ]; then       # acceso directo «Volver al selector» en el escritorio
  install -m755 -o "$USUARIO" "$AQUI/config/piker-selector.desktop" "/home/$USUARIO/Desktop/piker-selector.desktop"
  sudo -u "$USUARIO" gio set "/home/$USUARIO/Desktop/piker-selector.desktop" metadata::trusted true 2>/dev/null || true
fi

echo
echo "Listo. Reinicia la Pi para ver la pantalla de arranque:  sudo reboot"
echo "El panel esta en el menu de aplicaciones (PIker) o en http://127.0.0.1:8080/panel"
echo "Si hace falta, revisa /etc/piker/piker.conf (chip de la pantalla pequeña, direccion del sensor...)."
