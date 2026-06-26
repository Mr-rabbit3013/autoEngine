#!/usr/bin/env bash
# 加密打包脚本 - 使用 setup2.py 进行加密打包
# 不会修改原来的 setup.py

echo "=========================================="
echo "开始加密打包 CloudEngineApi"
echo "=========================================="

# 清理旧的构建目录
rm -rf ./encryptDist/
rm -rf ./build/
rm -rf ./encrypted/
mkdir ./encryptDist/

# 执行加密打包
python3 setup2.py bdist_wheel

if [ $? -eq 0 ]; then
    echo "=========================================="
    echo "✅ 加密打包成功！"
    echo "=========================================="
    echo "生成的加密 whl 包位于: ./encryptDist/"
    ls -lh ./encryptDist/*.whl
else
    echo "=========================================="
    echo "❌ 加密打包失败！"
    echo "=========================================="
    exit 1
fi

