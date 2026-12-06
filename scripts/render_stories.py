"""Genera docs/02-historias-de-usuario.md desde backlog.yaml (utilidad sin IA).

El backlog es la fuente de verdad; el documento de historias es su versión legible,
para que no se desfasen.

    python scripts/render_stories.py            # reescribe el documento
    python scripts/render_stories.py --check    # falla si no está al día (CI)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "02-historias-de-usuario.md"
HEADER = [
    "# Historias de usuario",
    "",
    "> Generadas por el agente de producto (nivel frontier) desde el documento funcional.",
    "> Validación: secciones obligatorias, juez LLM con la rúbrica INVEST",
    "> (`config/rubrics/historias_invest.yaml`) y aprobación humana.",
    "> La versión estructurada, con las tareas, está en `../backlog.yaml`; este documento",
    "> se genera desde ella con `scripts/render_stories.py`.",
    "",
]


def render() -> str:
    backlog = yaml.safe_load((ROOT / "backlog.yaml").read_text(encoding="utf-8"))
    tasks: dict[str, list[str]] = {}
    for t in backlog["tasks"]:
        tasks.setdefault(t["story"], []).append(t["id"])
    lines = list(HEADER)
    for s in backlog["stories"]:
        lines += [f"## {s['id']} {s['title']} ({s['points']} puntos)", ""]
        lines += [f"Como {s['as_a']}, quiero {s['i_want']}, para que {s['so_that']}.", ""]
        lines += [f"- {a[0].upper() + a[1:]}." for a in s["acceptance"]]
        lines += ["", f"Tareas: {', '.join(sorted(tasks.get(s['id'], [])))}.", ""]
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    text = render()
    if ap.parse_args().check:
        if OUT.read_text(encoding="utf-8") != text:
            sys.exit("Historias desfasadas: ejecuta python scripts/render_stories.py")
        print("historias al día")
        return
    OUT.write_text(text, encoding="utf-8")
    print(f"escrito {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
