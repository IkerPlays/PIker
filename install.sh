#!/usr/bin/env bash
# Instala PIker en Raspberry Pi OS (Bookworm, con escritorio). Ejecutar desde la carpeta del repositorio:
#   sudo ./install.sh            instala o actualiza
#   sudo ./install.sh --quitar   desinstala (no borra /etc/piker ni /var/lib/piker)
#   sudo ./install.sh --rapido   solo archivos, escritorio y servicios (lo usa el actualizador; sin apt ni aplicaciones)
#   sudo ./install.sh --sin-apps no instala las aplicaciones extra (Discord/Legcord, VLC, Telegram)
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Ejecuta con sudo: sudo ./install.sh" >&2; exit 1; }
DESTINO=/opt/piker
SERVICIOS=(piker piker-oled piker-sensor)
USUARIO="${SUDO_USER:-}"
AQUI="$(cd "$(dirname "$0")" && pwd)"
RAPIDO=0; SIN_APPS=0
case "${1:-}" in --rapido) RAPIDO=1 ;; --sin-apps) SIN_APPS=1 ;; esac

if [ "${1:-}" = "--quitar" ]; then
  for s in "${SERVICIOS[@]}"; do systemctl disable --now "$s.service" 2>/dev/null || true; rm -f "/etc/systemd/system/$s.service"; done
  systemctl daemon-reload
  rm -rf /etc/systemd/system/piker.service.d
  rm -f /etc/xdg/autostart/piker-pantalla.desktop /etc/xdg/autostart/piker-voz-boton.desktop /etc/xdg/autostart/piker-actualizador.desktop
  for d in panel selector chat musica hablar actualizaciones; do rm -f "/usr/share/applications/piker-$d.desktop"; done
  [ -n "$USUARIO" ] && for d in selector chat musica hablar; do rm -f "/home/$USUARIO/Desktop/piker-$d.desktop"; done || true
  rm -rf "$DESTINO"
  echo "PIker desinstalado. Se conservan /etc/piker y /var/lib/piker (tu configuracion y tus datos)."
  exit 0
fi

if [ "$RAPIDO" = 0 ]; then
  echo "==> Paquetes"
  apt-get update -qq
  apt-get install -y python3 python3-pil python3-smbus python3-tk i2c-tools udisks2 pipewire-pulse alsa-utils brightnessctl network-manager bluez curl git grim scrot espeak-ng pipewire-alsa playerctl fswebcam mpv flatpak libnotify-bin
  command -v chromium-browser >/dev/null || command -v chromium >/dev/null || apt-get install -y chromium-browser || apt-get install -y chromium
fi

echo "==> Archivos en $DESTINO"
mkdir -p "$DESTINO"
if [ "$AQUI" != "$DESTINO" ]; then                                 # (el actualizador ya lo ejecuta desde /opt/piker: no hay que copiar nada)
  cp -r "$AQUI/piker" "$AQUI/web" "$AQUI/bin" "$AQUI/config" "$AQUI/systemd" "$DESTINO/"
  if [ -d "$AQUI/.git" ]; then                                     # para poder actualizar desde el panel
    cp -r "$AQUI/.git" "$DESTINO/"
    # Los archivos que no se copian (README, docs, tests...) figurarian como «borrados» y el primer «git pull» con cambios en ellos fallaria.
    git -C "$DESTINO" ls-files -d | while IFS= read -r f; do git -C "$DESTINO" checkout -- "$f" 2>/dev/null || true; done
  fi
fi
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
for d in panel selector chat musica hablar actualizaciones; do install -Dm644 "$AQUI/config/piker-$d.desktop" "/usr/share/applications/piker-$d.desktop"; done
install -Dm644 "$AQUI/config/piker-pantalla.desktop" /etc/xdg/autostart/piker-pantalla.desktop
install -Dm644 "$AQUI/config/piker-voz-boton.desktop" /etc/xdg/autostart/piker-voz-boton.desktop       # boton de voz flotante (escritorio y Gaming Mode)
install -Dm644 "$AQUI/config/piker-actualizador.desktop" /etc/xdg/autostart/piker-actualizador.desktop # abre el panel de actualizaciones cuando hay algo
if [ -n "$USUARIO" ] && [ -d "/home/$USUARIO/Desktop" ]; then       # accesos directos en el escritorio
  for d in selector chat musica hablar; do
    install -m755 -o "$USUARIO" "$AQUI/config/piker-$d.desktop" "/home/$USUARIO/Desktop/piker-$d.desktop"
    sudo -u "$USUARIO" gio set "/home/$USUARIO/Desktop/piker-$d.desktop" metadata::trusted true 2>/dev/null || true
  done
fi

if [ "$RAPIDO" = 0 ] && [ "$SIN_APPS" = 0 ]; then
  echo "==> Aplicaciones extra (Discord con Legcord, VLC, Telegram): puede tardar varios minutos"
  "$DESTINO/bin/piker-apps-instalar" --basicas || echo "Aviso: alguna aplicacion no se instalo. Reintentalo desde la pestaña Apps del panel o con: sudo /opt/piker/bin/piker-apps-instalar --basicas"
fi

if [ "$RAPIDO" = 0 ] && [ "$SIN_APPS" = 0 ] && [ -n "$USUARIO" ]; then
  echo "==> Pi-Apps (tienda de aplicaciones para Raspberry Pi): puede tardar varios minutos"
  "$DESTINO/bin/piker-pipapps-instalar" || echo "Aviso: Pi-Apps no se instalo. Reintentalo desde la pestaña Apps o con: sudo /opt/piker/bin/piker-pipapps-instalar"
fi

echo
echo "Listo. Reinicia la Pi para ver la pantalla de arranque:  sudo reboot"
echo "El panel esta en el menu de aplicaciones (PIker) o en http://127.0.0.1:8080/panel"
echo "Si hace falta, revisa /etc/piker/piker.conf (chip de la pantalla pequeña, direccion del sensor...)."
