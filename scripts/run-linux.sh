#!/usr/bin/env bash
# Starts MiKoBots Studio from source on Linux.
set -euo pipefail

REPOSITORY_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# The 3D view (VTK) needs an X11 window, so Qt runs through XWayland on Wayland sessions.
export QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-xcb}"

cd "${REPOSITORY_ROOT}/MiKoBots_Studio/src"

exec "${REPOSITORY_ROOT}/.venv/bin/python" main.py "$@"
