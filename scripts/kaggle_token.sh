#!/usr/bin/env bash
# Configura las credenciales de la CLI de Kaggle 2.x en ~/.kaggle/access_token.
#
#   bash scripts/kaggle_token.sh
#
# Lo ejecuta Gabriel en su terminal. Pide el token sin mostrarlo y lo guarda con
# permisos 600. Ningún agente lo ejecuta ni lee el resultado.
# El token sale de https://www.kaggle.com/settings/api > "Generate New Token".
# Alternativa sin token: .venv/bin/kaggle auth login (OAuth en el navegador).
set -euo pipefail

DEST="$HOME/.kaggle/access_token"

if [ ! -t 0 ]; then
  echo "Ejecútalo en una terminal interactiva." >&2
  exit 1
fi

if [ -f "$DEST" ]; then
  read -rp "Ya existe $DEST. ¿Lo sustituyo? [s/N] " r
  [[ "$r" =~ ^[sS]$ ]] || { echo "Sin cambios."; exit 0; }
fi

read -rsp "Token de la API de Kaggle (no se muestra): " token
echo
[ -n "$token" ] || { echo "Token vacío." >&2; exit 1; }

mkdir -p "$(dirname "$DEST")"
chmod 700 "$(dirname "$DEST")"
umask 077
printf '%s' "$token" > "$DEST"
chmod 600 "$DEST"
unset token

echo "Guardado en $DEST (permisos 600)."
echo "Acepta las reglas en https://www.kaggle.com/competitions/kkbox-churn-prediction-challenge/rules"
echo "y luego: bash scripts/setup_wsl.sh --datos"
