#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
Automatiza el flujo de newsletter: genera el HTML con OpenCode (agente coordinador)
y postprocesa para crear un análisis JSON por noticia.

Uso:
  ./scripts/run_newsletter_pipeline.sh [opciones]

Opciones:
  --html PATH                    Usa un HTML existente (omite generación con OpenCode).
  --model NAME                   Modelo para el análisis por IDs (default: Openai GPT oss 120b).
  --delay-seconds N              Espera entre llamadas al modelo (default: 60).
  --agent NAME                   Agente de OpenCode para generar el HTML (default: daily-news-editor).
  --toon-url URL                 URL del TOON (default: NEWS_TOON_URL de config/.env).
  --opencode-timeout-seconds N   Timeout para OpenCode; al vencer mata el proceso/grupo (default: 1800, 0=sin timeout).
  --push                         Hace commit y push en el postproceso.
  --force                        Regenera análisis aunque ya existan.
  --instagram                    Publica en Instagram los análisis pendientes tras el postproceso.
  --instagram-dry-run            Simula la publicación en Instagram (no publica).
  --skip-generation              No llama a OpenCode; requiere --html.
  --dry-run                      Muestra las acciones sin ejecutarlas.
  -h, --help                     Muestra esta ayuda.

Variables de entorno útiles:
  OPENCODE_BIN               Binario de OpenCode (default: opencode).
  OPENCODE_TIMEOUT_SECONDS   Timeout para OpenCode en segundos (default: 1800, 0=sin timeout).
  PYTHON_BIN                 Binario de Python (default: python3 o python).
  NEWS_TOON_URL              URL del corpus TOON (puede venir de config/.env).

Ejemplo:
  ./scripts/run_newsletter_pipeline.sh --push --instagram
EOF
}

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

# Carga .env si existe (exporta variables simples KEY=VALUE)
if [[ -f "$ROOT_DIR/config/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "$ROOT_DIR/config/.env"
  set +a
fi

MODEL="Openai GPT oss 120b"
DELAY_SECONDS=60
AGENT="daily-news-editor"
TOON_URL="${NEWS_TOON_URL:-}"
HTML_PATH=""
DO_PUSH=0
FORCE=0
DO_INSTAGRAM=0
INSTAGRAM_DRY_RUN=0
SKIP_GENERATION=0
DRY_RUN=0
OPENCODE_TIMEOUT_SECONDS="${OPENCODE_TIMEOUT_SECONDS:-1800}"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --html)
      HTML_PATH="${2:-}"
      shift 2
      ;;
    --model)
      MODEL="${2:-}"
      shift 2
      ;;
    --delay-seconds)
      DELAY_SECONDS="${2:-}"
      shift 2
      ;;
    --agent)
      AGENT="${2:-}"
      shift 2
      ;;
    --toon-url)
      TOON_URL="${2:-}"
      shift 2
      ;;
    --opencode-timeout-seconds)
      OPENCODE_TIMEOUT_SECONDS="${2:-}"
      shift 2
      ;;
    --push)
      DO_PUSH=1
      shift
      ;;
    --force)
      FORCE=1
      shift
      ;;
    --instagram)
      DO_INSTAGRAM=1
      shift
      ;;
    --instagram-dry-run)
      DO_INSTAGRAM=1
      INSTAGRAM_DRY_RUN=1
      shift
      ;;
    --skip-generation)
      SKIP_GENERATION=1
      shift
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "ERROR: argumento no reconocido: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [[ "$SKIP_GENERATION" -eq 1 && -z "$HTML_PATH" ]]; then
  echo "ERROR: --skip-generation requiere --html" >&2
  exit 2
fi

if [[ -z "${PYTHON_BIN:-}" ]]; then
  if command -v python3 >/dev/null 2>&1; then
    PYTHON_BIN="python3"
  else
    PYTHON_BIN="python"
  fi
fi

run_opencode_with_timeout() {
  local timeout_s="$1"
  local workdir="$2"
  shift 2

  "$PYTHON_BIN" - "$timeout_s" "$workdir" "$@" <<'PY'
import os, signal, subprocess, sys

timeout_s = int(sys.argv[1])
workdir = sys.argv[2]
cmd = sys.argv[3:]

# Ejecuta en su propio grupo de procesos para poder matar también hijos/background.
proc = subprocess.Popen(cmd, cwd=workdir, start_new_session=True)


def _kill_group(sig: int) -> None:
    try:
        os.killpg(proc.pid, sig)
    except ProcessLookupError:
        pass
    except PermissionError:
        pass


def _handle_signal(signum: int, _frame) -> None:
    _kill_group(signum)
    try:
        proc.wait(timeout=30)
    except Exception:
        _kill_group(signal.SIGKILL)
        proc.wait()
    sys.exit(128 + signum)


signal.signal(signal.SIGTERM, _handle_signal)
signal.signal(signal.SIGINT, _handle_signal)

try:
    if timeout_s > 0:
        rc = proc.wait(timeout=timeout_s)
    else:
        rc = proc.wait()
except subprocess.TimeoutExpired:
    print(
        f"ERROR: OpenCode superó el timeout de {timeout_s}s; se termina el proceso y su grupo.",
        file=sys.stderr,
    )
    _kill_group(signal.SIGTERM)
    try:
        proc.wait(timeout=30)
    except subprocess.TimeoutExpired:
        _kill_group(signal.SIGKILL)
        proc.wait()
    sys.exit(124)

sys.exit(rc)
PY
}

if [[ -z "$HTML_PATH" ]]; then
  TS="$(TZ=Europe/Madrid date +%Y-%m-%d-%H-%M)"
  HTML_PATH="Newsletters/data/${TS}.html"
fi

mkdir -p "$(dirname "$ROOT_DIR/$HTML_PATH")"

if [[ "$SKIP_GENERATION" -eq 0 ]]; then
  if [[ -z "$TOON_URL" ]]; then
    echo "ERROR: falta NEWS_TOON_URL (config/.env o --toon-url)." >&2
    exit 2
  fi

  OPENCODE_BIN="${OPENCODE_BIN:-opencode}"
  if ! command -v "$OPENCODE_BIN" >/dev/null 2>&1; then
    echo "ERROR: no se encontró el binario de OpenCode ('$OPENCODE_BIN')." >&2
    echo "Instala OpenCode o usa --html para postprocesar un HTML ya generado." >&2
    exit 2
  fi

  # OpenCode se ejecuta con cwd en $ROOT_DIR/Newsletters; la ruta del prompt debe ser relativa a ese cwd.
  HTML_PATH_FOR_AGENT="$HTML_PATH"
  if [[ "$HTML_PATH_FOR_AGENT" == Newsletters/* ]]; then
    HTML_PATH_FOR_AGENT="${HTML_PATH_FOR_AGENT#Newsletters/}"
  fi

  PROMPT=$(cat <<EOF
Genera el informe Daily News Intelligence usando la skill daily-news-intelligence.

Fuente TOON (corpus principal): $TOON_URL
Archivo de salida HTML (ruta relativa a tu directorio de trabajo, Newsletters/): $HTML_PATH_FOR_AGENT

Requisitos obligatorios:
- Usa el agente/coordinador daily-news-editor y sigue Newsletters/AGENTS.md.
- Analiza el corpus completo de las últimas 24 horas (Europe/Madrid) y genera el HTML final.
- Guarda el HTML en $HTML_PATH_FOR_AGENT.
- Cada noticia (incluida la destacada) debe incluir atributos data-section, data-news-id, data-news-title, data-news-url y data-source-ids.
- data-source-ids debe contener solo IDs reales del TOON que respaldan esa noticia, separados por comas.
- No uses bloques globales analysis-news-ids-*.
- No envíes correos ni modifiques el corpus TOON.
EOF
)

  echo "==> Generando HTML con OpenCode (agente: $AGENT)"
  echo "    Salida:  $HTML_PATH"
  echo "    TOON:    $TOON_URL"
  echo "    Timeout: ${OPENCODE_TIMEOUT_SECONDS}s (0=sin timeout)"

  # Comando OpenCode (agente coordinador definido en Newsletters/.opencode/agents/daily-news-editor.md)
  OPENCODE_CMD=("$OPENCODE_BIN" run --agent "$AGENT" "$PROMPT")

  echo "    Comando: (cd Newsletters && $OPENCODE_BIN run --agent $AGENT \"<prompt>\")"
  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "[dry-run] no se ejecuta OpenCode"
  else
    run_opencode_with_timeout "$OPENCODE_TIMEOUT_SECONDS" "$ROOT_DIR/Newsletters" "${OPENCODE_CMD[@]}"
  fi
fi

if [[ ! -f "$ROOT_DIR/$HTML_PATH" && "$DRY_RUN" -eq 0 ]]; then
  echo "ERROR: no se encontró el HTML generado: $HTML_PATH" >&2
  exit 1
fi

echo "==> Postprocesando newsletter (análisis por noticia)"
echo "    HTML:      $HTML_PATH"
echo "    Modelo:    $MODEL"
echo "    Delay:     ${DELAY_SECONDS}s"
if [[ "$INSTAGRAM_DRY_RUN" -eq 1 ]]; then
  echo "    Instagram: dry-run"
elif [[ "$DO_INSTAGRAM" -eq 1 ]]; then
  echo "    Instagram: activado"
else
  echo "    Instagram: omitido"
fi

POST_CMD=("$PYTHON_BIN" -m src.procesar_newsletter --html "$HTML_PATH" --modelo "$MODEL" --delay-seconds "$DELAY_SECONDS")
if [[ "$DO_PUSH" -eq 1 ]]; then
  POST_CMD+=(--push)
fi
if [[ "$FORCE" -eq 1 ]]; then
  POST_CMD+=(--force)
fi
if [[ "$INSTAGRAM_DRY_RUN" -eq 1 ]]; then
  POST_CMD+=(--instagram-dry-run)
elif [[ "$DO_INSTAGRAM" -eq 1 ]]; then
  POST_CMD+=(--instagram)
fi

if [[ "$DRY_RUN" -eq 1 ]]; then
  printf '[dry-run] '
  printf '%q ' "${POST_CMD[@]}"
  printf '\n'
  exit 0
fi

"${POST_CMD[@]}"

echo "==> Flujo completado"
EOF
