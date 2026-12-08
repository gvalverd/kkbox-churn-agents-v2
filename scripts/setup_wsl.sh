#!/usr/bin/env bash
# Prepara el entorno del caso en WSL (Ubuntu). Se ejecuta desde la raíz del repositorio:
#
#   bash scripts/setup_wsl.sh            # entorno, framework, config y comprobaciones
#   bash scripts/setup_wsl.sh --datos    # además descarga y descomprime los datos de Kaggle
#
# No pide ni lee credenciales: la CLI de Kaggle usa las que hayas configurado tú
# (~/.kaggle/kaggle.json o la variable de entorno de tu token).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
FRAMEWORK="$(dirname "$ROOT")/agentic-dev-team"
cd "$ROOT"

echo "== 1. Dónde estamos"
case "$ROOT" in
  /mnt/*) echo "AVISO: el repositorio está en el disco de Windows ($ROOT)."
          echo "Con 30 GB de datos será muy lento. Muévelo a tu home de WSL (p. ej. ~/proyectos)."
          ;;
esac
grep -qi microsoft /proc/version && echo "WSL detectado" || echo "No parece WSL; sigo igualmente"
free -g | awk '/Mem:/ {print "Memoria visible en WSL: " $2 " GB"; if ($2 < 12) print "AVISO: sube la memoria de WSL en %UserProfile%\\.wslconfig (memory=16GB) y ejecuta wsl --shutdown"}'
df -BG "$HOME" | awk 'NR==2 {gsub("G","",$4); print "Disco libre en home: " $4 " GB"; if ($4 < 80) print "AVISO: hacen falta unos 80 GB libres (CSV + Parquet)"}'

echo "== 2. Paquetes del sistema"
need=()
for p in git python3 unzip 7z; do command -v "$p" >/dev/null || need+=("$p"); done
python3 -c "import venv" 2>/dev/null || need+=("python3-venv")
if [ ${#need[@]} -gt 0 ]; then
  pkgs=$(echo "${need[@]}" | sed 's/\b7z\b/p7zip-full/')
  echo "Instalando: $pkgs (pide tu contraseña de sudo)"
  sudo apt-get update -qq && sudo apt-get install -y -qq $pkgs python3-venv
fi

echo "== 3. Framework agentic-dev-team (clonado al lado, editable)"
[ -d "$FRAMEWORK/.git" ] || git clone https://github.com/gvalverd/agentic-dev-team.git "$FRAMEWORK"
git -C "$FRAMEWORK" pull --ff-only || true

echo "== 4. Entorno virtual"
[ -d .venv ] || python3 -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install -q --upgrade pip
python -m pip install -q -e "$FRAMEWORK[dev]"
python -m pip install -q -e . --no-deps
# six: dependencia de kaggle 2.x que su paquete no declara
python -m pip install -q pyyaml duckdb pyarrow polars kaggle six
# Librería del SOM bayesiano (activo A11), si está en la carpeta hermana
BAYESSOM="$(dirname "$ROOT")/bayes-som/python"
if [ -d "$BAYESSOM" ]; then python -m pip install -q -e "$BAYESSOM"; else echo "AVISO: no encuentro ../bayes-som (activo A11)"; fi

echo "== 5. Configuración del caso y adaptador de Claude Code"
python scripts/sync_config.py
python scripts/sync_adapter.py
python scripts/render_stories.py --check
agentic --config config run backlog.yaml --mode validate --only T01,T02,T03,T07 \
  --approvals approvals.yaml --log runs/setup.jsonl | tail -1

echo "== 6. Claude Code"
if command -v claude >/dev/null; then
  claude --version
else
  echo "Falta Claude Code en WSL. Instálalo siguiendo https://docs.claude.com/en/docs/claude-code/setup"
fi

if [ "${1:-}" = "--datos" ]; then
  echo "== 7. Datos de la competición"
  # La CLI 2.x usa OAuth (kaggle auth login) o ~/.kaggle/access_token; se comprueba
  # pidiendo la lista de ficheros, sin leer ninguna credencial.
  if ! kaggle competitions files kkbox-churn-prediction-challenge >/dev/null 2>&1; then
    echo "Kaggle no acepta las credenciales o no has aceptado las reglas de la competición."
    echo "Ejecuta .venv/bin/kaggle auth login (o bash scripts/kaggle_token.sh) y acepta las reglas en"
    echo "https://www.kaggle.com/competitions/kkbox-churn-prediction-challenge/rules"
    exit 1
  fi
  RAW="$ROOT/project/data/raw"
  mkdir -p "$RAW"
  kaggle competitions download kkbox-churn-prediction-challenge -p "$RAW"
  (cd "$RAW" && unzip -n -q ./*.zip && for f in ./*.7z; do 7z x -aos "$f" >/dev/null; done)
  find "$RAW" -name '*.csv' -exec ls -lh {} \; | awk '{print $5, $9}'
fi

echo
echo "Listo. Para trabajar con el equipo:"
echo "  source .venv/bin/activate && claude"
echo "  y dentro de Claude Code: /oleada 4   (o /tarea T05)"
