#!/usr/bin/env bash
# Copia docs/wiki a la wiki de GitHub (repositorio PIker.wiki). Antes, en GitHub: Settings > Features > Wikis,
# y crea una primera pagina cualquiera para que exista el repositorio de la wiki.
set -euo pipefail
AQUI="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d)"
git clone https://github.com/IkerPlays/PIker.wiki.git "$TMP"
cp -r "$AQUI"/docs/wiki/* "$TMP"/
cd "$TMP" && git add -A && git commit -m "Actualiza la guia" && git push
echo "Wiki publicada."
