#!/usr/bin/env bash
# 快速部署拆分包到远程服务器

set -e

echo "=========================================="
echo "拆分包快速部署脚本"
echo "=========================================="

# 检查参数
if [ $# -lt 1 ]; then
    echo "用法: $0 <服务器地址> [本地包路径]"
    echo ""
    echo "示例:"
    echo "  $0 user@192.168.1.100"
    echo "  $0 user@your-server /path/to/dist"
    exit 1
fi

SERVER=$1
DIST_PATH=${2:-"/Users/lingzhi/Workplace/AI_Workplace/CloudEngine/dist"}

# 检查包文件
UIAutomation_WHL="$DIST_PATH/bee_uiautomation-1.0.0-py3-none-any.whl"
ROBOT_WHL="$DIST_PATH/auto_engine_desktop-1.0.0-py3-none-any.whl"

if [ ! -f "$UIAutomation_WHL" ]; then
    echo "❌ 未找到: $UIAutomation_WHL"
    exit 1
fi

if [ ! -f "$ROBOT_WHL" ]; then
    echo "❌ 未找到: $ROBOT_WHL"
    exit 1
fi

echo "✅ 找到包文件:"
echo "   1. $(basename "$UIAutomation_WHL") - $(du -h "$UIAutomation_WHL" | cut -f1)"
echo "   2. $(basename "$ROBOT_WHL") - $(du -h "$ROBOT_WHL" | cut -f1)"
echo ""

# 上传
echo "📤 上传包到服务器..."
scp "$UIAutomation_WHL" "$SERVER:/tmp/" || {
    echo "❌ 上传 bee_uiautomation 失败"
    exit 1
}
echo "  ✓ bee_uiautomation 上传完成"

scp "$ROBOT_WHL" "$SERVER:/tmp/" || {
    echo "❌ 上传 auto_engine_desktop 失败"
    exit 1
}
echo "  ✓ auto_engine_desktop 上传完成"
echo ""

# 在服务器上部署
echo "🚀 在服务器上部署..."

ssh "$SERVER" << 'REMOTE_DEPLOY'
set -e

echo "🧹 清理旧版本..."
sudo pkill -f desktop_client 2>/dev/null || true
sleep 1

pip3 uninstall -y desktopappsdk auto_engine_desktop bee-uiautomation 2>/dev/null || true
rm -rf ~/.cache/pip
find /usr/local/lib/python3.9/dist-packages -name "*desktop_client*" -delete 2>/dev/null || true
find /usr/local/lib/python3.9/dist-packages -name "*auto_engine_desktop*" -delete 2>/dev/null || true
find /usr/local/lib/python3.9/dist-packages -name "*bee_uiautomation*" -delete 2>/dev/null || true

echo "✅ 清理完成"
echo ""

echo "📦 安装包（使用本地依赖解析）..."
# 方案 A: 按顺序安装（推荐）
pip3 install --no-cache-dir /tmp/bee_uiautomation-1.0.0-py3-none-any.whl
echo "  ✓ bee_uiautomation 安装完成"

pip3 install --no-cache-dir /tmp/auto_engine_desktop-1.0.0-py3-none-any.whl
echo "  ✓ auto_engine_desktop 安装完成"

echo "✅ 所有包安装完成"
echo ""

REMOTE_DEPLOY

echo "✅ 部署完成"
echo ""

# 验证安装
echo "🔍 验证安装..."

ssh "$SERVER" python3 << 'VERIFY_SCRIPT'
import sys
import platform

print("系统: {} {}".format(platform.system(), platform.machine()))
print("Python: {}".format(sys.version.split()[0]))
print("-" * 60)

try:
    import bee_uiautomation
    print("✅ bee_uiautomation")
    
    from desktop_client import CloudEngineCore
    print("✅ desktop_client")
    
    from desktop_client.drivers.automation_impl.drivers_context_impl import DriversContext
    print("✅ automation_impl 引用 bee_uiautomation 成功")
    
    print("-" * 60)
    print("🎉 所有模块验证通过！")
    
except Exception as e:
    print("❌ 验证失败: {}".format(e))
    import traceback
    traceback.print_exc()
    sys.exit(1)
VERIFY_SCRIPT

echo ""
echo "=========================================="
echo "✅ 部署和验证全部完成！"
echo "=========================================="
echo ""
echo "下一步: 在服务器上运行应用"
echo "  ssh $SERVER"
echo "  python3 -m desktop_client [参数]"
echo "=========================================="

