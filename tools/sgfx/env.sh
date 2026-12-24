# env.sh - settings and helpers for every script here. Source it, don't run it: . "$(dirname "$(realpath "$0")")/env.sh"
# Reads $SGFX_ENV, sgfx.env in the repo root and ~/.config/sgfx.env (see sgfx.env.example). The first that sets a variable wins, the shell's own before all.
# Gives ROOT, SET_NAME and SET_FILE (SovietGFX, sovietgfx: from Makefile.config), BLENDER, SGFX_GPU, SGFX_THREADS, OTTD, OPENGFX, PATH with .venv/bin, and -h/--help for the calling script.
SGFX_TOOLS=$(dirname "$(realpath "${BASH_SOURCE[0]}")")
ROOT=$(dirname "$(dirname "$SGFX_TOOLS")")
if [ "${1:-}" = -h ] || [ "${1:-}" = --help ]; then
    awk 'NR > 1 { if (!/^#/) exit; sub(/^# ?/, ""); print }' "$0"; exit 0
fi
for _f in "${SGFX_ENV:-}" "$ROOT/sgfx.env" "$HOME/.config/sgfx.env"; do
    [ -n "$_f" ] && [ -f "$_f" ] || continue
    while IFS='=' read -r _k _v || [ -n "$_k" ]; do
        [[ $_k =~ ^[A-Z_]+$ ]] || continue
        [ -n "${!_k+x}" ] || export "$_k=${_v/#\~/$HOME}"
    done < "$_f"
done
mkdir -p "$ROOT/qa"          # git-ignored: pictures and logs
if [ -z "${BLENDER:-}" ]; then
    BLENDER=$HOME/.local/opt/blender-4.3.2-linux-x64/blender
    [ -x "$BLENDER" ] || BLENDER=$(command -v blender || echo "$BLENDER")
fi
OTTD=${OTTD:-$HOME/.local/opt/openttd-16.0-linux-generic-amd64/openttd}
SET_NAME=$(sed -n 's/^REPO_NAME *?*= *//p' "$ROOT/Makefile.config"); SET_FILE=$(sed -n 's/^PROJECT_FILENAME *?*= *//p' "$ROOT/Makefile.config")
export SET_NAME SET_FILE BLENDER OTTD SGFX_GPU=${SGFX_GPU-OPTIX} SGFX_THREADS=${SGFX_THREADS:-14} OPENGFX=${OPENGFX:-}
case ":$PATH:" in *":$ROOT/.venv/bin:"*) ;; *) export PATH=$ROOT/.venv/bin:$HOME/.local/bin:$PATH;; esac
unset _f _k _v
