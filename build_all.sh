#!/usr/bin/env bash
set -e

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DIST_DIR="${ROOT_DIR}/dist"

mkdir -p "${DIST_DIR}"

build_module() {
  local name="$1"; shift
  local dir="$1"; shift
  local setup_py="${1:-setup.py}"; shift || true

  echo "==== Building ${name} (setup: ${setup_py}) in ${dir} ===="
  cd "${ROOT_DIR}/${dir}"
  python3 "${setup_py}" bdist_wheel --dist-dir "${DIST_DIR}" "$@"
  cd "${ROOT_DIR}"
  echo "==== Done ${name} ===="
}

# EngineApi（纯 Python，无加密）
build_module "auto-engine-api" "EngineApi"

# EngineBridge（Cython，但无 PyArmor 加密）
build_module "auto-engine-bridge" "EngineBridge"

# EngineCore（纯 Python，不加密、不用 C++/Cython 编译）
build_module "engine-core" "EngineCore" "setup_plain.py"

# DesktopClientSdk（桌面端 SDK：auto_engine_desktop-1.0.0-py3-none-any，plain 无加密，bee-uiautomation 为可选依赖）
build_module "auto-engine-desktop" "DesktopClientSdk" "setup_plain.py"

echo "All modules built. Wheels are in ${DIST_DIR}"
