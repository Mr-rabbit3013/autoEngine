#!/bin/bash

# 清理脚本 - 清除所有构建产物

echo "=========================================="
echo "清理构建产物"
echo "=========================================="

echo ""
echo "清理以下内容："
echo "  - build/ 目录"
echo "  - dist/ 目录"
echo "  - *.egg-info/ 目录"
echo "  - 源代码中的编译文件 (.so, .pyd, .c, .cpp)"
echo ""

# 删除构建目录
rm -rf build
rm -rf dist
rm -rf *.egg-info

# 清理源代码目录中可能残留的编译文件
find desktop_client -name "*.so" -delete 2>/dev/null || true
find desktop_client -name "*.pyd" -delete 2>/dev/null || true
find desktop_client -name "*.c" -delete 2>/dev/null || true
find desktop_client -name "*.cpp" -delete 2>/dev/null || true
find desktop_client -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
find desktop_client -name "*.pyc" -delete 2>/dev/null || true

echo "✓ 清理完成！"
echo ""
echo "所有构建产物已删除，源代码目录已恢复干净状态 ✅"
