# VS Code + WSL con estos repositorios, paso a paso

Objetivo: los tres repositorios (`agentic-dev-team`, `kkbox-churn-agents-v2` y `bayes-som`)
clonados **dentro de WSL**, abiertos en VS Code en una sola ventana y con Claude Code
lanzando el equipo de agentes. GitHub es el punto de encuentro: tú (y los agentes) hacéis
`push` desde WSL, y Claude en la app de escritorio o en la web lee lo publicado desde allí.

## 1. WSL (una vez, en Windows)

1. PowerShell como administrador: `wsl --install -d Ubuntu`. Reinicia y crea tu usuario
   de Linux cuando se abra Ubuntu.
2. Memoria y disco para los 30 GB de KKBox. Crea `C:\Users\gabri\.wslconfig` con:

   ```ini
   [wsl2]
   memory=16GB
   processors=8
   ```

   y en PowerShell: `wsl --shutdown`. Ajusta los números a tu equipo: deja al menos 4 GB
   a Windows.

## 2. VS Code (una vez, en Windows)

1. Instala VS Code en Windows (no dentro de Ubuntu).
2. Extensión **WSL** (`ms-vscode-remote.remote-wsl`).
3. Comprueba que en Ubuntu existe el comando `code` (lo pone la extensión): abre Ubuntu y
   escribe `code --version`.

## 3. Git y GitHub dentro de Ubuntu (una vez)

```bash
sudo apt update && sudo apt install -y git gh python3-venv unzip p7zip-full
git config --global user.name "Gabriel Valverde Castilla"
git config --global user.email "TU_CORREO_DE_GITHUB"
git config --global core.autocrlf input      # finales de línea de Linux
gh auth login                                # GitHub.com, HTTPS, abre el navegador
gh auth setup-git                            # git usa la sesión de gh: no hace falta token a mano
```

## 4. Clonar los tres repositorios, uno al lado del otro

Los scripts de los casos buscan `agentic-dev-team` y `bayes-som` en la carpeta de al lado,
así que tienen que estar juntos:

```bash
mkdir -p ~/proyectos && cd ~/proyectos
gh repo clone gvalverd/agentic-dev-team
gh repo clone gvalverd/kkbox-churn-agents-v2
gh repo clone gvalverd/bayes-som
```

Las copias de `Documents\GitHub` en Windows quedan obsoletas: trabaja solo en las de WSL.
Trabajar en `/mnt/c/...` desde WSL es mucho más lento y da problemas de permisos y de
finales de línea.

## 5. Preparar cada proyecto

```bash
cd ~/proyectos/kkbox-churn-agents-v2 && bash scripts/setup_wsl.sh         # sin datos
cd ~/proyectos/bayes-som && bash scripts/setup_wsl.sh                      # Python, JDK, sbt
```

Cuando quieras los datos de KKBox (tus credenciales de Kaggle en `~/.kaggle/kaggle.json`,
con permisos `chmod 600`): `bash scripts/setup_wsl.sh --datos`.

## 6. Abrir los tres en VS Code

```bash
cd ~/proyectos/kkbox-churn-agents-v2
code proyectos.code-workspace
```

La primera vez VS Code instala su servidor en WSL; abajo a la izquierda debe poner
**WSL: Ubuntu**. El fichero `proyectos.code-workspace` abre los tres repositorios en la
misma ventana y recomienda las extensiones.

Extensiones (se instalan "en WSL", VS Code lo pregunta): Python, Pylance, Ruff, YAML,
Even Better TOML, GitHub Pull Requests, LaTeX Workshop (para el paper), Scala (Metals)
para `bayes-som/scala`, R (para el paquete de R cuando exista) y la de Claude Code.

Intérprete de Python: `Ctrl+Shift+P` → *Python: Select Interpreter* → el `.venv` de cada
repositorio.

## 7. Claude Code y el equipo de agentes

1. Instala Claude Code **dentro de Ubuntu** siguiendo
   https://docs.claude.com/en/docs/claude-code/setup, e inicia sesión con tu cuenta.
2. En el terminal integrado de VS Code (que ya es de WSL):

   ```bash
   cd ~/proyectos/kkbox-churn-agents-v2
   source .venv/bin/activate
   claude
   ```

3. Dentro de Claude Code:
   - `/oleada 4`: lanza en paralelo las tareas de la oleada, cada una en su rama y su
     worktree (`../wt/...`).
   - `/tarea T05`: una sola tarea.
   - Los subagentes, los comandos y los hooks están en `.claude/` y se regeneran con
     `python scripts/sync_adapter.py`.
4. Antes de la ingesta (T08 y T42) aprueba T01 y T02 en `approvals.yaml`. Si no, el equipo
   se para y avisa.

## 8. Flujo de cada día

```bash
git switch main && git pull          # en cada repositorio
# ... Claude Code trabaja: ramas por tarea, commits con el ID, validación ...
git push -u origin <rama>
gh pr create --fill                  # un pull request por rama; la CI lo valida
```

Para que el Project de GitHub refleje el backlog (una vez, y cada vez que cambie):

```bash
gh auth refresh -s project
python scripts/sync_github.py --repo gvalverd/kkbox-churn-agents-v2 --project "KKBox churn: equipo de agentes"
```

## 9. Si algo falla

- `code: command not found` en Ubuntu: reinstala la extensión WSL y abre una terminal nueva.
- `git` pide usuario y contraseña: `gh auth setup-git`.
- CI en rojo por el framework: si `agentic-dev-team` es privado, crea en cada repositorio
  el secreto `FRAMEWORK_TOKEN` (token de solo lectura de ese repositorio) o hazlo público.
- Memoria insuficiente con los registros de uso: sube `memory` en `.wslconfig` y
  `wsl --shutdown`.
