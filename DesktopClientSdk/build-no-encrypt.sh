#!/usr/bin/env bash
echo "=========================================="
echo "构建 BeeDesktopClientSdk（无加密版本）"
echo "适用于 Docker/虚拟机等特殊环境"
echo "=========================================="

# 清理
rm -rf ./dist/
rm -rf ./build/
rm -rf ./bee_uiautomation.egg-info/
rm -rf ./AutoEngineRobot.egg-info/
rm -rf ./bkAutoRobot.egg-info/

echo ""
echo "阶段 1/2: 打包 bee-uiautomation（独立包）"
echo "=========================================="
python3 setup_uiautomation.py bdist_wheel 2>&1 | tail -5

if [ ! -f dist/bee_uiautomation-*.whl ]; then
    echo "❌ bee_uiautomation 打包失败！"
    exit 1
fi

BEE_UIA_WHL=$(ls -t dist/bee_uiautomation-*.whl | head -n 1)
BEE_UIA_SIZE=$(du -h "$BEE_UIA_WHL" | cut -f1)
echo "✅ bee_uiautomation: $BEE_UIA_SIZE"

echo ""
echo "阶段 2/2: 打包 desktop_client（无加密）"
echo "=========================================="

# 使用 setup_plain.py（无加密打包）
python3 setup_plain.py bdist_wheel 2>&1 | tail -5

ROBOT_WHL=$(ls -t dist/*robot-*.whl 2>/dev/null | grep -v bee_uiautomation | head -n 1)

if [ -z "$ROBOT_WHL" ]; then
    echo "❌ desktop_client 打包失败！"
    exit 1
fi
ROBOT_SIZE=$(du -h "$ROBOT_WHL" | cut -f1)
echo "✅ auto_engine_desktop: $ROBOT_SIZE"

# 复制到顶层 dist
if [ -d "../../../dist" ]; then
    echo ""
    echo "复制到顶层 dist 目录..."
    cp dist/*.whl ../../../dist/
    echo "  ✓ 所有包已复制"
fi

# 清理
rm -rf ./build/
rm -rf ./bee_uiautomation.egg-info/
rm -rf ./AutoEngineRobot.egg-info/
rm -rf ./bkAutoRobot.egg-info/

echo ""
echo "=========================================="
echo "✅ 构建完成（无加密版本）"
echo "=========================================="
echo ""
echo "生成的包:"
echo ""

for whl in dist/*.whl; do
    if [ -f "$whl" ]; then
        size=$(du -h "$whl" | cut -f1)
        name=$(basename "$whl")
        echo "  📦 $name ($size)"
    fi
done

echo ""
echo "=========================================="
echo "安装命令:"
echo "=========================================="
echo ""
echo "  pip3 install dist/bee_uiautomation-1.0.0-py3-none-any.whl"
echo "  pip3 install dist/auto*robot-*.whl"
echo ""
echo "或使用 --find-links:"
echo ""
echo "  pip3 install --find-links=dist/ dist/auto*robot-*.whl"
echo ""
echo "=========================================="
echo "说明:"
echo "=========================================="
echo ""
echo "  此版本未使用 PyArmor 加密"
echo "  适用于 Docker、虚拟机等特殊环境"
echo "  文件小、速度快、100% 兼容"
echo ""
echo "=========================================="

