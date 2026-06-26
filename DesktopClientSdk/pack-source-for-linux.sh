#!/usr/bin/env bash
# 打包源码，供 Linux ARM64 服务器编译

echo "=========================================="
echo "打包源码供 Linux 服务器编译"
echo "=========================================="

cd "$(dirname "$0")"

# 输出文件
OUTPUT_DIR="../"
OUTPUT_FILE="BeeDesktopClientSdk-src-for-linux.tar.gz"

echo ""
echo "打包源码..."

tar czf "$OUTPUT_DIR/$OUTPUT_FILE" \
    --exclude='dist' \
    --exclude='build' \
    --exclude='*.egg-info' \
    --exclude='__pycache__' \
    --exclude='desktop_client_*' \
    --exclude='*.pyc' \
    --exclude='*.pyo' \
    --exclude='.DS_Store' \
    --exclude='*.tar.gz' \
    desktop_client/ \
    setup.py \
    setup_uiautomation.py \
    setup_plain.py \
    setupencode.py \
    build-cython.sh \
    build-no-encrypt.sh \
    LICENSE \
    CYTHON_BUILD_GUIDE.md \
    WHICH_VERSION_TO_USE.md

if [ $? -eq 0 ]; then
    echo "✅ 源码包创建成功"
    echo ""
    echo "文件位置: $OUTPUT_DIR/$OUTPUT_FILE"
    echo "文件大小: $(du -h "$OUTPUT_DIR/$OUTPUT_FILE" | cut -f1)"
    echo ""
    echo "=========================================="
    echo "下一步："
    echo "=========================================="
    echo ""
    echo "1. 上传到 Linux 服务器："
    echo "   scp $OUTPUT_DIR/$OUTPUT_FILE user@your-server:/tmp/"
    echo ""
    echo "2. 在服务器上解压并编译："
    echo "   ssh user@your-server"
    echo "   cd /tmp && tar xzf $OUTPUT_FILE"
    echo "   cd BeeDesktopClientSdk"
    echo "   pip3 install Cython wheel"
    echo "   ./build-cython.sh"
    echo ""
    echo "3. 安装："
    echo "   pip3 install dist/bee_uiautomation-*.whl"
    echo "   pip3 install dist/auto_engine_desktop-*-linux_aarch64.whl"
    echo ""
    echo "=========================================="
else
    echo "❌ 打包失败"
    exit 1
fi

