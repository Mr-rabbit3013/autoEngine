#!/bin/bash

# Cython 编译脚本（保留原始 .py 文件）
# 用于将 engine_bridge 目录下的所有 Python 文件编译为 .so 文件
# 但保留原始 .py 文件以便调试

set -e  # 遇到错误立即退出

echo "=========================================="
echo "开始 Cython 编译 Engine Bridge (保留源码)"
echo "=========================================="

# 清理旧的编译文件
echo "清理旧的编译文件..."
rm -rf build dist *.egg-info
find engine_bridge -name "*.so" -delete
find engine_bridge -name "*.c" -delete
find engine_bridge -name "*.cpp" -delete
find engine_bridge -name "*.pyd" -delete

# 编译扩展模块
echo "使用 Cython 编译 Python 文件..."
python3 setupcython.py build_ext --inplace

# 检查编译是否成功
if [ $? -eq 0 ]; then
    echo "✓ 编译成功！"
    
    # 统计编译后的文件
    so_count=$(find engine_bridge -name "*.so" | wc -l)
    echo "✓ 生成了 $so_count 个 .so 文件"
    
    # 删除 .c 文件（保留 .py 和 .so）
    echo "清理中间文件..."
    find engine_bridge -name "*.c" -delete
    find engine_bridge -name "*.cpp" -delete
    
    echo "✓ 清理完成（保留了原始 .py 文件）"
else
    echo "✗ 编译失败！"
    exit 1
fi

# 构建 wheel 包
echo "构建 wheel 包..."
python3 setupcython.py bdist_wheel

if [ $? -eq 0 ]; then
    echo "=========================================="
    echo "✓ 构建完成！"
    echo "=========================================="
    echo "Wheel 包位置: dist/"
    ls -lh dist/
    
    # 复制到上级 dist 目录
    if [ -d "../dist" ]; then
        cp dist/*.whl ../dist/
        echo "✓ 已复制到 ../dist/"
    fi
else
    echo "✗ 构建失败！"
    exit 1
fi

echo "=========================================="
echo "✓ 全部完成！"
echo "=========================================="

