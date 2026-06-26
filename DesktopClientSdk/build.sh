5#!/usr/bin/env bash

# Cython 编译脚本 - 所有编译产物输出到 build 目录

set -e  # 遇到错误立即退出

echo "=========================================="
echo "开始 Cython 编译 Desktop Client SDK"
echo "=========================================="

# 清理旧的构建文件
echo "步骤 1: 清理旧的构建文件..."
rm -rf ./build ./dist *.egg-info

# 备份原始代码
echo "步骤 2: 备份原始代码..."
cp -r desktop_client desktop_client_backup

# 移除 uiautomation（已独立打包）
echo "步骤 3: 移除 uiautomation（已独立打包）..."
if [ -d "desktop_client/drivers/automation_impl/uiautomation" ]; then
    rm -rf desktop_client/drivers/automation_impl/uiautomation
    echo "  ✓ 已删除 uiautomation"
fi

echo ""
echo "步骤 4: 使用 Cython 编译..."
# 编译扩展模块
python3 setup.py build_ext --inplace 2>&1 | grep -E "cythonizing|compiling" | head -20 || true

if [ $? -ne 0 ]; then
    echo "❌ 编译失败！"
    rm -rf desktop_client
    mv desktop_client_backup desktop_client
    exit 1
fi

echo "✓ 编译成功！"

# 统计编译产物
so_count=$(find desktop_client -name "*.so" 2>/dev/null | wc -l | tr -d ' ')
pyd_count=$(find desktop_client -name "*.pyd" 2>/dev/null | wc -l | tr -d ' ')
total=$((so_count + pyd_count))
echo "✓ 生成了 ${total} 个编译文件 (${so_count} .so, ${pyd_count} .pyd)"

echo ""
echo "步骤 5: 删除所有 Python 源码（包括 __init__.py 和 __main__.py）..."
# 删除所有 .py 文件（包括 __init__.py 和 __main__.py），因为都已编译成 .so
find desktop_client -name "*.py" -type f -delete 2>/dev/null || true

PY_REMAINING=$(find desktop_client -name "*.py" 2>/dev/null | wc -l | tr -d ' ')
SO_COUNT=$(find desktop_client -name "*.so" -o -name "*.pyd" 2>/dev/null | wc -l | tr -d ' ')
echo "  ✓ 剩余 .py 文件: $PY_REMAINING 个（应该为 0）"
echo "  ✓ 编译的 .so/.pyd 文件: $SO_COUNT 个"

if [ "$PY_REMAINING" -gt 0 ]; then
    echo "  ⚠️  警告：仍有 ${PY_REMAINING} 个 .py 文件未删除"
fi

echo ""
echo "步骤 5.5: 为有 .so 文件的目录创建空的 __init__.py（用于包结构）..."
# 为所有包含 .so 文件的目录创建空的 __init__.py
find desktop_client -type d | while read dir; do
    # 检查目录中是否有 .so 或 .pyd 文件
    if find "$dir" -maxdepth 1 -name "*.so" -o -name "*.pyd" | grep -q .; then
        init_file="$dir/__init__.py"
        if [ ! -f "$init_file" ]; then
            touch "$init_file"
            echo "  ✓ 创建: $init_file"
        fi
    fi
done

INIT_COUNT=$(find desktop_client -name "__init__.py" 2>/dev/null | wc -l | tr -d ' ')
echo "  ✓ 创建了 ${INIT_COUNT} 个空的 __init__.py 文件（用于包结构）"

echo ""
echo "步骤 6: 清理中间文件..."
# 清理 Cython 生成的 .c 文件
find desktop_client -name "*.c" -delete 2>/dev/null || true
find desktop_client -name "*.cpp" -delete 2>/dev/null || true
echo "✓ 中间文件已清理"

echo ""
echo "步骤 7: 准备打包..."
# 临时移动 backup 到外部，避免被打包
mv desktop_client_backup ../desktop_client_backup_temp

echo ""
echo "步骤 7.5: 验证打包前状态（确保只有空的 __init__.py，没有其他 .py 源码）..."
# 再次确认删除所有非 __init__.py 的 .py 文件（包括 __main__.py）
find desktop_client -name "*.py" ! -name "__init__.py" -type f -delete 2>/dev/null || true

# 确保所有 __init__.py 都是空的
find desktop_client -name "__init__.py" -type f ! -empty -exec sh -c 'echo -n "" > "$1"' _ {} \; 2>/dev/null || true

# 验证：检查是否还有非 __init__.py 的 .py 文件
NON_INIT_PY=$(find desktop_client -name "*.py" ! -name "__init__.py" 2>/dev/null | wc -l | tr -d ' ')
INIT_COUNT=$(find desktop_client -name "__init__.py" 2>/dev/null | wc -l | tr -d ' ')
PY_COUNT=$(find desktop_client -name "*.py" 2>/dev/null | wc -l | tr -d ' ')
SO_COUNT=$(find desktop_client -name "*.so" -o -name "*.pyd" 2>/dev/null | wc -l | tr -d ' ')

echo "  ✓ 剩余 .py 文件: $PY_COUNT 个（应该等于 __init__.py 数量: $INIT_COUNT）"
echo "  ✓ __init__.py 文件: $INIT_COUNT 个（空的，用于包结构）"
echo "  ✓ 编译的 .so/.pyd 文件: $SO_COUNT 个"

if [ "$NON_INIT_PY" -gt 0 ]; then
    echo "  ⚠️  警告：发现 ${NON_INIT_PY} 个非 __init__.py 的 .py 文件，正在强制删除..."
    find desktop_client -name "*.py" ! -name "__init__.py" -type f -delete 2>/dev/null || true
fi

# 验证所有 __init__.py 都是空的
NON_EMPTY_INIT=$(find desktop_client -name "__init__.py" -type f ! -empty 2>/dev/null | wc -l | tr -d ' ')
if [ "$NON_EMPTY_INIT" -gt 0 ]; then
    echo "  ⚠️  警告：发现 ${NON_EMPTY_INIT} 个非空的 __init__.py 文件，正在清空..."
    find desktop_client -name "__init__.py" -type f ! -empty -exec sh -c 'echo -n "" > "$1"' _ {} \; 2>/dev/null || true
else
    echo "  ✅ 所有 __init__.py 文件都是空的（无源码，仅用于包结构）"
fi

echo ""
echo "步骤 7.6: 构建 wheel 包（包含 .so 二进制文件和空的 __init__.py）..."
# 打包（包含 .so 文件和空的 __init__.py，空的 __init__.py 用于标识包结构）
# 自定义的 bdist_wheel 命令会自动从 wheel 包中移除非空的 .py 文件，保留空的 __init__.py
echo "  执行: python3 setup.py bdist_wheel"
python3 setup.py bdist_wheel 2>&1 | tee /tmp/build_wheel.log | tail -20

PACK_EXIT=$?

# 恢复原始代码
echo ""
echo "步骤 8: 恢复原始代码..."
rm -rf desktop_client
mv ../desktop_client_backup_temp desktop_client
echo "  ✓ 源码目录已恢复"

if [ $PACK_EXIT -ne 0 ]; then
    echo "❌ 打包失败！"
    echo "查看完整日志: /tmp/build_wheel.log"
    tail -50 /tmp/build_wheel.log
    exit 1
fi

echo "✓ Wheel 包构建成功！"

# 检查生成的 wheel 包
WHEEL_FILE=$(ls -t dist/*robot-*.whl 2>/dev/null | head -n 1)
if [ -z "$WHEEL_FILE" ]; then
    echo "❌ 未找到生成的 wheel 包！"
    exit 1
fi

WHEEL_SIZE=$(ls -lh "$WHEEL_FILE" | awk '{print $5}')
echo "  生成的包: $(basename "$WHEEL_FILE") ($WHEEL_SIZE)"

# 复制到项目根目录的 dist 目录
echo ""
echo "步骤 9: 复制 wheel 包到项目根目录 dist/..."
ROOT_DIST_DIR="../../../dist"

# 确保目标目录存在
if [ ! -d "$ROOT_DIST_DIR" ]; then
    mkdir -p "$ROOT_DIST_DIR"
    echo "  ✓ 已创建目录: $ROOT_DIST_DIR"
fi

# 复制 wheel 包
cp "$WHEEL_FILE" "$ROOT_DIST_DIR/"
if [ $? -eq 0 ]; then
    echo "  ✓ 已复制到: $ROOT_DIST_DIR/$(basename "$WHEEL_FILE")"
    
    # 显示目标目录中的文件
    echo ""
    echo "  项目根目录 dist/ 中的包:"
    ls -lh "$ROOT_DIST_DIR"/*.whl 2>/dev/null | awk '{print "    - " $9 " (" $5 ")"}'
else
    echo "  ⚠️  警告：复制到 $ROOT_DIST_DIR 失败"
fi

# 验证源代码目录是否干净
echo ""
echo "=========================================="
echo "步骤 10: 验证构建结果"
echo "=========================================="

# 检查源代码目录是否保持干净
so_in_source=$(find desktop_client -name "*.so" 2>/dev/null | wc -l | tr -d ' ')
if [ "$so_in_source" -eq 0 ]; then
    echo "✅ 源代码目录干净（无 .so 文件）"
else
    echo "⚠️  源代码目录中发现 ${so_in_source} 个 .so 文件"
fi

# 检查 wheel 包内容
WHEEL_FILE=$(ls -t dist/*robot-*.whl 2>/dev/null | head -n 1)
if [ -f "$WHEEL_FILE" ]; then
    echo ""
    echo "Wheel 包内容检查:"
    
    # 检查二进制文件
    SO_COUNT=$(unzip -l "$WHEEL_FILE" | grep -E "\.so$|\.pyd$" | wc -l | tr -d ' ')
    echo "  二进制文件 (.so/.pyd): $SO_COUNT 个"
    
    # 检查 Python 源码（应该只有空的 __init__.py，没有其他 .py 文件）
    PY_COUNT=$(unzip -l "$WHEEL_FILE" | grep "\.py$" | wc -l | tr -d ' ')
    INIT_COUNT=$(unzip -l "$WHEEL_FILE" | grep "__init__.py" | wc -l | tr -d ' ')
    MAIN_COUNT=$(unzip -l "$WHEEL_FILE" | grep "__main__.py" | wc -l | tr -d ' ')
    echo "  .py 文件总数: $PY_COUNT 个"
    echo "  __init__.py: $INIT_COUNT 个（应该是空的）"
    echo "  __main__.py: $MAIN_COUNT 个（应该为 0）"
    
    # 检查 __init__.py 是否都是空的
    if [ "$INIT_COUNT" -gt 0 ]; then
        TEMP_DIR=$(mktemp -d)
        unzip -q "$WHEEL_FILE" -d "$TEMP_DIR" 2>/dev/null || true
        NON_EMPTY_INIT=0
        for init_file in $(find "$TEMP_DIR" -name "__init__.py" -type f 2>/dev/null); do
            SIZE=$(stat -f%z "$init_file" 2>/dev/null || stat -c%s "$init_file" 2>/dev/null || echo "0")
            if [ "$SIZE" -gt 0 ]; then
                NON_EMPTY_INIT=$((NON_EMPTY_INIT + 1))
            fi
        done
        rm -rf "$TEMP_DIR"
        
        if [ "$NON_EMPTY_INIT" -eq 0 ] && [ "$MAIN_COUNT" -eq 0 ]; then
            echo "  ✅ 所有 __init__.py 都是空的（无源码），没有 __main__.py"
        elif [ "$NON_EMPTY_INIT" -gt 0 ]; then
            echo "  ⚠️  警告：发现 ${NON_EMPTY_INIT} 个非空的 __init__.py 文件"
        fi
    fi
    
    if [ "$MAIN_COUNT" -gt 0 ]; then
        echo "  ⚠️  警告：仍包含 ${MAIN_COUNT} 个 __main__.py 文件"
        # 列出这些文件
        echo "  包含的 __main__.py 文件："
        unzip -l "$WHEEL_FILE" | grep "__main__.py" | awk '{print "    - " $4}'
    fi
fi

# ============ 步骤 11: 编译启动脚本包 ============
echo ""
echo "=========================================="
echo "步骤 11: 编译启动脚本包 (bee-robot-starter)"
echo "=========================================="

if [ -f "setup_robot_start.py" ]; then
    echo "  执行: python3 setup_robot_start.py bdist_wheel"
    python3 setup_robot_start.py bdist_wheel 2>&1 | tee /tmp/build_robot_start.log | tail -10
    
    if [ $? -eq 0 ]; then
        ROBOT_START_WHL=$(ls -t dist/*robot-starter*.whl 2>/dev/null | head -n 1)
        if [ -n "$ROBOT_START_WHL" ]; then
            ROBOT_START_SIZE=$(ls -lh "$ROBOT_START_WHL" | awk '{print $5}')
            echo "  ✓ 启动脚本包构建成功: $(basename "$ROBOT_START_WHL") ($ROBOT_START_SIZE)"
            
            # 复制到项目根目录 dist
            if [ -d "$ROOT_DIST_DIR" ]; then
                cp "$ROBOT_START_WHL" "$ROOT_DIST_DIR/"
                echo "  ✓ 已复制到: $ROOT_DIST_DIR/$(basename "$ROBOT_START_WHL")"
            fi
        else
            echo "  ⚠️  警告：未找到生成的启动脚本包"
        fi
    else
        echo "  ⚠️  警告：启动脚本包构建失败，查看日志: /tmp/build_robot_start.log"
    fi
else
    echo "  ⚠️  警告：未找到 setup_robot_start.py，跳过启动脚本包编译"
fi

# ============ 步骤 12: 编译 uiautomation 包 ============
echo ""
echo "=========================================="
echo "步骤 12: 编译 uiautomation 包 (bee-uiautomation)"
echo "=========================================="

if [ -f "setup_uiautomation.py" ]; then
    echo "  执行: python3 setup_uiautomation.py bdist_wheel"
    python3 setup_uiautomation.py bdist_wheel 2>&1 | tee /tmp/build_uiautomation.log | tail -10
    
    if [ $? -eq 0 ]; then
        UIAUTOMATION_WHL=$(ls -t dist/*uiautomation*.whl 2>/dev/null | head -n 1)
        if [ -n "$UIAUTOMATION_WHL" ]; then
            UIAUTOMATION_SIZE=$(ls -lh "$UIAUTOMATION_WHL" | awk '{print $5}')
            echo "  ✓ uiautomation 包构建成功: $(basename "$UIAUTOMATION_WHL") ($UIAUTOMATION_SIZE)"
            
            # 复制到项目根目录 dist
            if [ -d "$ROOT_DIST_DIR" ]; then
                cp "$UIAUTOMATION_WHL" "$ROOT_DIST_DIR/"
                echo "  ✓ 已复制到: $ROOT_DIST_DIR/$(basename "$UIAUTOMATION_WHL")"
            fi
        else
            echo "  ⚠️  警告：未找到生成的 uiautomation 包"
        fi
    else
        echo "  ⚠️  警告：uiautomation 包构建失败，查看日志: /tmp/build_uiautomation.log"
    fi
else
    echo "  ⚠️  警告：未找到 setup_uiautomation.py，跳过 uiautomation 包编译"
fi

# 显示构建产物
echo ""
echo "构建产物："
echo "  - 本地 dist/:"
ls -lh dist/*.whl 2>/dev/null | awk '{print "    " $9 " (" $5 ")"}' || echo "    (无)"

if [ -d "$ROOT_DIST_DIR" ]; then
    echo "  - 项目根目录 dist/:"
    ls -lh "$ROOT_DIST_DIR"/*.whl 2>/dev/null | awk '{print "    " $9 " (" $5 ")"}' || echo "    (无)"
fi

echo ""
echo "=========================================="
echo "✅ 构建完成！"
echo "=========================================="
echo ""
echo "目录状态："
echo "  - desktop_client/      ← 源代码（已恢复）✅"
echo "  - dist/                ← wheel 包（本地）✅"
if [ -d "$ROOT_DIST_DIR" ]; then
    echo "  - $ROOT_DIST_DIR/     ← wheel 包（项目根目录）✅"
fi
echo ""
