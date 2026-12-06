#!/usr/bin/env bash
# Crea el repositorio en GitHub, sube el historial y monta el GitHub Project con las
# historias y tareas del backlog. Se ejecuta UNA vez, desde la raíz del repositorio,
# con tu sesión de la CLI de GitHub (gh). Privado por defecto: cámbialo a público cuando
# quieras con `gh repo edit --visibility public --accept-visibility-change-consequences`.
#
#   bash scripts/publicar_github.sh               # privado
#   bash scripts/publicar_github.sh --public      # público
set -euo pipefail

OWNER="${OWNER:-gvalverd}"
REPO="kkbox-churn-agents"
VISIBILITY="--private"
[ "${1:-}" = "--public" ] && VISIBILITY="--public"

command -v gh >/dev/null || { echo "Instala la CLI de GitHub: https://cli.github.com"; exit 1; }
gh auth status >/dev/null || gh auth login
# El GitHub Project necesita el permiso "project" en tu sesión de gh.
gh auth refresh -h github.com -s project

if ! gh repo view "$OWNER/$REPO" >/dev/null 2>&1; then
  gh repo create "$OWNER/$REPO" $VISIBILITY --source . --remote origin \
    --description "Caso KKBox (WSDM Cup 2018) con agentic-dev-team: fuga temporal, supervivencia, SOM bayesiano y decisión" \
    --push
else
  git remote get-url origin >/dev/null 2>&1 || git remote add origin "https://github.com/$OWNER/$REPO.git"
  git push -u origin main
fi
git push origin --all

gh repo edit "$OWNER/$REPO" --add-topic churn --add-topic agents --add-topic survival-analysis \
  --add-topic bayesian --add-topic self-organizing-map --add-topic kaggle

python -m pip install -e ".[dev]" >/dev/null
python scripts/sync_config.py
python scripts/sync_github.py --repo "$OWNER/$REPO" --project "KKBox churn: equipo de agentes"
echo "Hecho: https://github.com/$OWNER/$REPO  ·  Project en https://github.com/users/$OWNER/projects"
