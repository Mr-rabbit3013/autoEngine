#!/usr/bin/env bash
# 验证 wheel 包中的跨平台支持

echo "=========================================="
echo "验证跨平台运行时库"
echo "=========================================="

WHEEL_FILE=$(ls -t dist/auto_engine_desktop-*.whl 2>/dev/null | head -n 1)

if [ -z "$WHEEL_FILE" ]; then
    echo "❌ 未找到 wheel 包文件"
    exit 1
fi

echo "检查文件: $WHEEL_FILE"
echo "文件大小: $(du -h "$WHEEL_FILE" | cut -f1)"
echo ""

# 定义需要检查的平台
PLATFORMS=("darwin_universal" "linux_aarch64" "linux_x86_64" "windows_x86_64")
PLATFORM_NAMES=("macOS (Intel+ARM)" "Linux ARM64" "Linux x86_64" "Windows x86_64")

echo "检查关键目录的运行时库..."
echo ""

# 检查 drivers/automation_impl（最关键的目录）
echo "📁 drivers/automation_impl/pyarmor_runtime_000000/"
for i in "${!PLATFORMS[@]}"; do
    platform="${PLATFORMS[$i]}"
    name="${PLATFORM_NAMES[$i]}"
    
    if [[ "$platform" == "windows_x86_64" ]]; then
        pattern="drivers/automation_impl/pyarmor_runtime_000000/$platform/pyarmor_runtime.pyd"
    else
        pattern="drivers/automation_impl/pyarmor_runtime_000000/$platform/pyarmor_runtime.so"
    fi
    
    count=$(unzip -l "$WHEEL_FILE" 2>/dev/null | grep -c "$pattern" || echo "0")
    
    if [ "$count" -gt 0 ]; then
        size=$(unzip -l "$WHEEL_FILE" 2>/dev/null | grep "$pattern" | awk '{print $1}')
        size_kb=$((size / 1024))
        echo "  ✅ $name ($platform) - ${size_kb}KB"
    else
        echo "  ❌ $name ($platform) - 缺失！"
    fi
done

echo ""
echo "检查所有加密目录的运行时库数量..."
echo ""

# 统计各平台运行时库总数
for i in "${!PLATFORMS[@]}"; do
    platform="${PLATFORMS[$i]}"
    name="${PLATFORM_NAMES[$i]}"
    
    if [[ "$platform" == "windows_x86_64" ]]; then
        count=$(unzip -l "$WHEEL_FILE" 2>/dev/null | grep -c "$platform/pyarmor_runtime.pyd" || echo "0")
    else
        count=$(unzip -l "$WHEEL_FILE" 2>/dev/null | grep -c "$platform/pyarmor_runtime.so" || echo "0")
    fi
    
    echo "  $name: $count 个运行时库"
done

echo ""
echo "=========================================="
echo "验证完成"
echo "=========================================="

