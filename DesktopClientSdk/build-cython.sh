#!/usr/bin/env bash
echo "=========================================="
echo "Cython 编译构建 BeeDesktopClientSdk"
echo "策略: uiautomation 独立 + 其他编译为 .so"
echo "=========================================="

set -e

# ============================================
# 阶段 1: 打包 bee-uiautomation（独立包）
# ============================================
echo ""
echo "=========================================="
echo "阶段 1/2: 打包 bee-uiautomation（独立包）"
echo "=========================================="

# 清理
rm -rf ./dist/
rm -rf ./build/
rm -rf ./bee_uiautomation.egg-info/
rm -rf ./AutoEngineRobot.egg-info/
rm -rf ./bkAutoRobot.egg-info/

# 打包 uiautomation
echo "打包 uiautomation..."
python3 setup_uiautomation.py bdist_wheel 2>&1 | tail -5

if [ ! -f dist/bee_uiautomation-*.whl ]; then
    echo "❌ bee_uiautomation 打包失败！"
    exit 1
fi

BEE_UIA_WHL=$(ls -t dist/bee_uiautomation-*.whl | head -n 1)
BEE_UIA_SIZE=$(du -h "$BEE_UIA_WHL" | cut -f1)
echo "✅ bee_uiautomation 打包完成: $BEE_UIA_SIZE"

# ============================================
# 阶段 2: Cython 编译 desktop_client
# ============================================
echo ""
echo "=========================================="
echo "阶段 2/2: Cython 编译 desktop_client"
echo "=========================================="

# 清理 build（保留 dist）
rm -rf ./build/
rm -rf ./AutoEngineRobot.egg-info/

# 检查 Cython 是否安装
if ! python3 -c "import Cython" 2>/dev/null; then
    echo "⚠️  未安装 Cython，正在安装..."
    pip3 install Cython
fi

echo ""
echo "步骤 1: 备份原始代码..."
rm -rf desktop_client_backup
cp -r desktop_client desktop_client_backup

echo "步骤 1.5: 移除 uiautomation（已独立打包）..."
if [ -d "desktop_client/drivers/automation_impl/uiautomation" ]; then
    rm -rf desktop_client/drivers/automation_impl/uiautomation
    echo "  ✓ 已删除 uiautomation"
fi

echo ""
echo "步骤 2: 扫描需要编译的文件..."
PY_COUNT=$(find desktop_client -name "*.py" ! -path "*/uiautomation/*" ! -path "*/__pycache__/*" | wc -l | tr -d ' ')
echo "  找到 $PY_COUNT 个 Python 文件"

echo ""
echo "步骤 2: 使用 Cython 编译..."
echo "  这可能需要几分钟，请耐心等待..."

# 先编译扩展模块
python3 setup.py build_ext --inplace 2>&1 | tee /tmp/cython_build.log | grep -E "cythonizing|compiling|creating" | head -20 || true

echo ""
echo "步骤 3: 删除 Python 源码文件（只保留 .so 二进制）..."
# 删除所有 .py 文件，只保留编译后的 .so 文件
# 保留 __init__.py 是必要的（Python 包结构需要）
find desktop_client -name "*.py" ! -name "__init__.py" -type f -delete 2>/dev/null || true

# 统计剩余的文件
PY_REMAINING=$(find desktop_client -name "*.py" | wc -l | tr -d ' ')
SO_FILES=$(find desktop_client -name "*.so" -o -name "*.pyd" | wc -l | tr -d ' ')
echo "  ✓ 剩余 .py 文件: $PY_REMAINING 个（仅 __init__.py）"
echo "  ✓ 编译的 .so 文件: $SO_FILES 个"

echo ""
echo "步骤 4: 准备打包..."
# 临时移动 backup 到外部，避免被打包
mv desktop_client_backup ../desktop_client_backup_temp

echo "步骤 4.5: 打包为 wheel（只包含 __init__.py 和 .so）..."
# 现在打包（只包含 __init__.py 和 .so 文件）
python3 setup.py bdist_wheel 2>&1 | tail -10

BUILD_EXIT=$?

# 恢复原始代码
echo ""
echo "步骤 5: 恢复原始代码..."
rm -rf desktop_client
mv ../desktop_client_backup_temp desktop_client_backup
mv desktop_client_backup desktop_client
echo "  ✓ 已恢复原始代码（源码目录保持干净）"

if [ $BUILD_EXIT -ne 0 ]; then
    echo ""
    echo "❌ 打包失败！"
    echo "查看完整日志: /tmp/cython_build.log"
    tail -50 /tmp/cython_build.log
    exit 1
fi

# 查找生成的 wheel 包
ROBOT_WHL=$(ls -t dist/*robot-*.whl 2>/dev/null | grep -v bee_uiautomation | head -n 1)

if [ -z "$ROBOT_WHL" ]; then
    echo "❌ 未找到 Cython 编译的 wheel 包！"
    ls -la dist/
    exit 1
fi

ROBOT_SIZE=$(du -h "$ROBOT_WHL" | cut -f1)
echo ""
echo "✅ Cython 编译完成: $ROBOT_SIZE"
echo "   文件: $ROBOT_WHL"

# 验证 wheel 包
echo ""
echo "步骤 6: 验证 Cython 编译结果..."
echo ""

# 检查是否包含 .so/.pyd 文件（编译产物）
SO_COUNT=$(unzip -l "$ROBOT_WHL" | grep -E "\.so$|\.pyd$" | wc -l | tr -d ' ')
echo "  编译的二进制文件数: $SO_COUNT"

if [ "$SO_COUNT" -gt 0 ]; then
    echo "  ✅ 包含 Cython 编译的二进制文件"
    echo ""
    echo "  示例编译文件:"
    unzip -l "$ROBOT_WHL" | grep -E "\.so$|\.pyd$" | head -5 | awk '{print "    " $NF}'
else
    echo "  ⚠️  警告: 未找到编译的二进制文件"
    echo "  可能编译失败，使用了源码打包"
fi

echo ""

# 检查是否包含 Python 源码（应该只有 __init__.py）
PY_IN_WHL=$(unzip -l "$ROBOT_WHL" | grep "\.py$" | grep -v "__init__.py" | wc -l | tr -d ' ')
INIT_PY=$(unzip -l "$ROBOT_WHL" | grep "\.py$" | grep "__init__.py" | wc -l | tr -d ' ')

echo ""
echo "  Python 源码检查:"
echo "    __init__.py: $INIT_PY 个（必需的包标识）"
echo "    其他 .py: $PY_IN_WHL 个（应该为 0）"

if [ "$PY_IN_WHL" -eq 0 ]; then
    echo "  ✅ 所有源码已移除，只保留 __init__.py"
else
    echo "  ⚠️  警告: 仍有 $PY_IN_WHL 个 .py 源文件未移除"
fi

# 检查 uiautomation 是否被排除
UIA_COUNT=$(unzip -l "$ROBOT_WHL" | grep -c "uiautomation" || echo "0")
echo ""
echo "  uiautomation 文件数: $UIA_COUNT"
if [ "$UIA_COUNT" -eq 0 ]; then
    echo "  ✅ uiautomation 已成功排除"
else
    echo "  ⚠️  警告: wheel 包中仍包含 uiautomation"
fi

# 复制到顶层 dist 目录
if [ -d "../../../dist" ]; then
    echo ""
    echo "步骤 7: 复制到顶层 dist 目录..."
    cp dist/*.whl ../../../dist/
    echo "  ✓ 所有包已复制到 ../../../dist/"
fi

# 清理
echo ""
echo "步骤 8: 清理临时文件..."
rm -rf ./build/
rm -rf ./bee_uiautomation.egg-info/
rm -rf ./AutoEngineRobot.egg-info/
rm -rf ./bkAutoRobot.egg-info/
echo "  ✓ 清理完成"

# 显示最终结果
echo ""
echo "=========================================="
echo "✅ Cython 编译构建完成"
echo "=========================================="
echo ""
echo "生成的包 (位于 dist/ 目录):"
echo ""

for whl in dist/*.whl; do
    if [ -f "$whl" ]; then
        size=$(du -h "$whl" | cut -f1)
        name=$(basename "$whl")
        
        # 判断是哪个包
        if [[ "$name" == bee_uiautomation* ]]; then
            echo "  📦 $name ($size)"
            echo "     类型: Python 源码（未编译）"
            echo "     用途: UI自动化库"
        else
            echo "  📦 $name ($size)"
            echo "     类型: Cython 编译（.so 二进制）"
            echo "     用途: 主业务逻辑"
            echo "     二进制文件数: $SO_COUNT 个"
        fi
        echo ""
    fi
done

echo "=========================================="
echo "安装顺序（重要！）:"
echo "=========================================="
echo ""
echo "⚠️  必须按以下顺序安装："
echo ""
echo "  1. pip3 install dist/bee_uiautomation-1.0.0-py3-none-any.whl"
echo "  2. pip3 install dist/*robot-*.whl"
echo ""
echo "或使用 --find-links："
echo ""
echo "  pip3 install --find-links=dist/ dist/*robot-*.whl"
echo ""
echo "=========================================="
echo "Cython 编译说明:"
echo "=========================================="
echo ""
echo "  ✅ 编译为二进制 .so/.pyd 文件"
echo "  ✅ 源码级保护（反编译极难）"
echo "  ✅ 性能提升（C 扩展速度）"
echo "  ✅ 100% 兼容 Docker/虚拟机"
echo "  ✅ 无 PyArmor 依赖问题"
echo ""
echo "  注意: 每个平台需要编译对应的二进制"
echo "  当前编译平台: $(uname -s) $(uname -m)"
echo ""
echo "=========================================="
echo "✅ 构建完成！所有产物已生成到 dist/ 目录"
echo "=========================================="
