#!/bin/bash

# Cython 编译脚本（不污染源码目录，不删除源代码）
# - 编译产物（build/dist/*.so/*.whl 等）输出到系统临时目录
# - 源码目录不做任何删除/覆盖操作
#
# 可选环境变量：
# - ENGINEBRIDGE_CYTHON_TMPDIR：指定临时输出目录（默认自动 mktemp）
# - ENGINEBRIDGE_KEEP_TMPDIR：是否保留临时目录（默认 1 保留；设为 0 则构建结束后删除）
# - ENGINEBRIDGE_COPY_WHEEL：是否复制 wheel 到 ../dist（默认 1；设为 0 则不复制）

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TMP_ROOT="${TMPDIR:-/tmp}"
KEEP_TMPDIR="${ENGINEBRIDGE_KEEP_TMPDIR:-1}"
COPY_WHEEL="${ENGINEBRIDGE_COPY_WHEEL:-1}"

if [ -n "${ENGINEBRIDGE_CYTHON_TMPDIR:-}" ]; then
  WORK_DIR="${ENGINEBRIDGE_CYTHON_TMPDIR}"
  mkdir -p "${WORK_DIR}"
else
  WORK_DIR="$(mktemp -d "${TMP_ROOT%/}/engineBridge-cython-XXXXXX")"
fi

cleanup() {
  if [ "${KEEP_TMPDIR}" = "0" ]; then
    rm -rf "${WORK_DIR}" || true
  fi
}
trap cleanup EXIT

echo "=========================================="
echo "开始 Cython 编译 Engine Bridge（临时目录构建，不删除源码）"
echo "=========================================="
echo "源码目录: ${SCRIPT_DIR}"
echo "临时产物目录: ${WORK_DIR}"

# 准备临时工作目录：复制构建脚本；源码目录用软链接引用，避免任何写入/删除
cp "${SCRIPT_DIR}/setupcython.py" "${WORK_DIR}/setupcython.py"
if [ -f "${SCRIPT_DIR}/MANIFEST_CYTHON.in" ]; then
  cp "${SCRIPT_DIR}/MANIFEST_CYTHON.in" "${WORK_DIR}/MANIFEST_CYTHON.in"
fi

if [ -e "${WORK_DIR}/engine_bridge" ]; then
  rm -rf "${WORK_DIR}/engine_bridge"
fi
ln -s "${SCRIPT_DIR}/engine_bridge" "${WORK_DIR}/engine_bridge"

pushd "${WORK_DIR}" >/dev/null

echo "清理临时目录旧产物..."
rm -rf build dist *.egg-info MANIFEST.in || true

# 确保使用正确的 MANIFEST.in 文件（setuptools 默认查找 MANIFEST.in）
MANIFEST_COPIED=false
if [ -f "MANIFEST_CYTHON.in" ]; then
  cp MANIFEST_CYTHON.in MANIFEST.in
  MANIFEST_COPIED=true
  echo "✓ 已复制 MANIFEST_CYTHON.in 为 MANIFEST.in"
fi

echo "使用 Cython 编译（不使用 --inplace，避免产物落到源码目录）..."
python3 setupcython.py build_ext

echo "构建 wheel 包（产物在临时目录 dist/）..."
python3 setupcython.py bdist_wheel

echo "=========================================="
echo "✓ 构建完成！"
echo "=========================================="
echo "Wheel 包位置: ${WORK_DIR}/dist/"
ls -lh dist/ || true

# 复制到上级 dist 目录（可选）
if [ "${COPY_WHEEL}" = "1" ] && [ -d "${SCRIPT_DIR}/../dist" ]; then
  cp dist/*.whl "${SCRIPT_DIR}/../dist/" || true
  echo "✓ 已复制 wheel 到 ${SCRIPT_DIR}/../dist/"
fi

# 清理临时 MANIFEST.in 文件（如果是从 MANIFEST_CYTHON.in 复制的）
if [ "${MANIFEST_COPIED}" = true ] && [ -f "MANIFEST.in" ]; then
  rm -f MANIFEST.in
  echo "✓ 已清理临时 MANIFEST.in 文件"
fi

popd >/dev/null

echo "=========================================="
echo "✓ 全部完成！"
echo "临时产物目录: ${WORK_DIR}"
echo "（提示：如需自动删除临时目录，可设置 ENGINEBRIDGE_KEEP_TMPDIR=0）"
echo "=========================================="

