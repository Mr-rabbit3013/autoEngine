#!/usr/bin/env bash

# 混合编译脚本 - Cython编译 + PyArmor加密
# - models/, runtime/, utils/, execute/, ext_modules/, clients/, communications/ 用 Cython 编译成 .so
# - drivers/ 用 PyArmor 加密
# - 其他保持原样

set -e  # 遇到错误立即退出

echo "=========================================="
echo "开始混合编译 Desktop Client SDK"
echo "  - Cython 编译: models, runtime, utils, execute, ext_modules, clients, communications"
echo "  - PyArmor 加密: drivers"
echo "=========================================="

# ============ 步骤 1: 清理旧的构建文件 ============
echo ""
echo "步骤 1: 清理旧的构建文件..."
rm -rf ./build ./dist *.egg-info

# 清理源代码目录中的编译产物
find desktop_client -name "*.so" -delete 2>/dev/null || true
find desktop_client -name "*.pyd" -delete 2>/dev/null || true
find desktop_client -name "*.c" -delete 2>/dev/null || true
find desktop_client -name "*.cpp" -delete 2>/dev/null || true

echo "✓ 清理完成"

# ============ 步骤 2: Cython 编译 ============
echo ""
echo "步骤 2: 使用 Cython 编译指定目录..."
python3 setup_hybrid.py build_ext --build-lib build/lib

if [ $? -ne 0 ]; then
    echo "❌ Cython 编译失败！"
    exit 1
fi

echo "✓ Cython 编译成功！"

# 统计编译产物
so_count=$(find build/lib -name "*.so" 2>/dev/null | wc -l | tr -d ' ')
pyd_count=$(find build/lib -name "*.pyd" 2>/dev/null | wc -l | tr -d ' ')
total=$((so_count + pyd_count))
echo "✓ 生成了 ${total} 个 Cython 编译文件 (${so_count} .so, ${pyd_count} .pyd)"

# ============ 步骤 3: 检查 PyArmor 并加密 drivers ============
echo ""
echo "步骤 3: 检查 PyArmor 环境..."

# 检查 PyArmor 是否安装
if command -v pyarmor &> /dev/null; then
    PYARMOR_CMD="pyarmor"
elif [ -f "$HOME/Library/Python/3.9/bin/pyarmor" ]; then
    PYARMOR_CMD="$HOME/Library/Python/3.9/bin/pyarmor"
elif [ -f "$HOME/.local/bin/pyarmor" ]; then
    PYARMOR_CMD="$HOME/.local/bin/pyarmor"
else
    echo "⚠️  警告：未找到 pyarmor，跳过加密步骤"
    echo "提示：可执行 'pip install pyarmor' 安装"
    PYARMOR_CMD=""
fi

if [ -n "$PYARMOR_CMD" ]; then
    PYARMOR_VERSION=$($PYARMOR_CMD --version 2>/dev/null | head -n 1)
    echo "✓ 找到 PyArmor: $PYARMOR_VERSION"
    
    # 获取主版本号
    MAJOR_VERSION=$(echo "$PYARMOR_VERSION" | grep -oE '[0-9]+' | head -n 1)
    
    echo ""
    echo "开始 PyArmor 加密 drivers/ 目录..."
    
    # 准备加密临时目录
    ENCRYPT_TEMP="build/encrypt_temp"
    ENCRYPTED_OUTPUT="build/encrypted"
    
    rm -rf "$ENCRYPT_TEMP" "$ENCRYPTED_OUTPUT"
    mkdir -p "$ENCRYPT_TEMP" "$ENCRYPTED_OUTPUT"
    
    # 复制 drivers 目录到临时目录（排除 uiautomation）
    if [ -d "desktop_client/drivers" ]; then
        # 创建临时目录结构
        mkdir -p "$ENCRYPT_TEMP/drivers"
        
        # 复制 drivers 下的所有内容，但排除 automation_impl/uiautomation
        echo "复制 drivers/ 到临时目录（排除 uiautomation）..."
        rsync -av --exclude='automation_impl/uiautomation' \
                  desktop_client/drivers/ "$ENCRYPT_TEMP/drivers/" || {
            # 如果 rsync 不可用，使用 cp 和手动删除
            cp -r desktop_client/drivers/* "$ENCRYPT_TEMP/drivers/" 2>/dev/null || true
            rm -rf "$ENCRYPT_TEMP/drivers/automation_impl/uiautomation" 2>/dev/null || true
        }
        echo "✓ 已复制 drivers/ 到临时目录（已排除 uiautomation）"
        
        # 根据 PyArmor 版本执行加密
        if [ "$MAJOR_VERSION" -ge 8 ]; then
            # PyArmor 8.x/9.x
            echo "使用 PyArmor $MAJOR_VERSION.x (gen 命令)"
            $PYARMOR_CMD gen -O "$ENCRYPTED_OUTPUT/drivers" -r "$ENCRYPT_TEMP/drivers"
        else
            # PyArmor 7.x
            echo "使用 PyArmor $MAJOR_VERSION.x (obfuscate 命令)"
            $PYARMOR_CMD obfuscate --output "$ENCRYPTED_OUTPUT/drivers" --recursive "$ENCRYPT_TEMP/drivers"
        fi
        
        if [ $? -eq 0 ]; then
            echo "✓ drivers/ 加密成功"
            
            # 将加密后的文件复制到 build/lib
            rm -rf "build/lib/desktop_client/drivers"
            mkdir -p "build/lib/desktop_client"
            cp -r "$ENCRYPTED_OUTPUT/drivers" "build/lib/desktop_client/"
            echo "✓ 已复制加密后的 drivers/ 到构建目录"
            
            # 单独复制未加密的 uiautomation 目录
            if [ -d "desktop_client/drivers/automation_impl/uiautomation" ]; then
                mkdir -p "build/lib/desktop_client/drivers/automation_impl"
                cp -r "desktop_client/drivers/automation_impl/uiautomation" \
                      "build/lib/desktop_client/drivers/automation_impl/"
                echo "✓ 已复制 uiautomation/ 目录（未加密）"
            fi
        else
            echo "❌ PyArmor 加密失败"
            exit 1
        fi
    else
        echo "⚠️  警告：desktop_client/drivers 目录不存在"
    fi
else
    echo "⚠️  跳过加密步骤（未安装 PyArmor）"
fi

# ============ 步骤 4: 处理未编译的文件 ============
echo ""
echo "步骤 4: 处理其他文件..."

# 删除 build/lib 中已编译目录的 .py 文件（保留 __init__.py 和排除目录）
COMPILED_DIRS="models runtime utils execute ext_modules clients communications"
for dir in $COMPILED_DIRS; do
    if [ -d "build/lib/desktop_client/$dir" ]; then
        # 特殊处理：clients 目录需要保留 callback 子目录的 .py 文件
        if [ "$dir" == "clients" ]; then
            # 删除 clients 目录下的 .py 文件，但排除 callback 子目录
            find "build/lib/desktop_client/$dir" -name "*.py" ! -name "__init__.py" -not -path "*/callback/*" -type f -delete 2>/dev/null || true
            echo "✓ 已删除 $dir/ 中的 .py 文件（保留 __init__.py 和 callback/）"
        # 特殊处理：communications 目录需要保留 observables 子目录的 .py 文件
        elif [ "$dir" == "communications" ]; then
            find "build/lib/desktop_client/$dir" -name "*.py" ! -name "__init__.py" -not -path "*/observables/*" -type f -delete 2>/dev/null || true
            echo "✓ 已删除 $dir/ 中的 .py 文件（保留 __init__.py 和 observables/）"
        else
            find "build/lib/desktop_client/$dir" -name "*.py" ! -name "__init__.py" -type f -delete 2>/dev/null || true
            echo "✓ 已删除 $dir/ 中的 .py 文件（保留 __init__.py）"
        fi
    fi
done

# 确保排除的目录被复制到 build/lib
echo ""
echo "复制排除目录（未编译）..."

if [ -d "desktop_client/clients/callback" ] && [ ! -d "build/lib/desktop_client/clients/callback" ]; then
    mkdir -p "build/lib/desktop_client/clients"
    cp -r "desktop_client/clients/callback" "build/lib/desktop_client/clients/"
    echo "✓ 已复制 clients/callback/ 目录（保持原样）"
fi

if [ -d "desktop_client/communications/observables" ] && [ ! -d "build/lib/desktop_client/communications/observables" ]; then
    mkdir -p "build/lib/desktop_client/communications"
    cp -r "desktop_client/communications/observables" "build/lib/desktop_client/communications/"
    echo "✓ 已复制 communications/observables/ 目录（保持原样）"
fi

# 复制其他未处理的目录（排除已编译和已加密的）
echo ""
echo "复制其他目录到构建目录..."

# 获取所有子目录
for item in desktop_client/*; do
    if [ -d "$item" ]; then
        dir_name=$(basename "$item")
        
        # 跳过已处理的目录
        case "$dir_name" in
            models|runtime|utils|execute|ext_modules|clients|communications|drivers)
                continue
                ;;
            __pycache__|.git|build|dist)
                continue
                ;;
            *)
                # 复制其他目录
                if [ ! -d "build/lib/desktop_client/$dir_name" ]; then
                    cp -r "$item" "build/lib/desktop_client/"
                    echo "✓ 已复制目录: $dir_name"
                fi
                ;;
        esac
    fi
done

echo "✓ 文件处理完成"

# ============ 步骤 5: 清理中间文件 ============
echo ""
echo "步骤 5: 清理中间文件..."

# 清理 Cython 生成的 .c/.cpp 文件
find build/lib -name "*.c" -delete 2>/dev/null || true
find build/lib -name "*.cpp" -delete 2>/dev/null || true

# 清理临时目录
rm -rf build/cython_temp
rm -rf build/encrypt_temp
rm -rf build/encrypted

echo "✓ 中间文件已清理"

# ============ 步骤 6: 构建 wheel 包 ============
echo ""
echo "步骤 6: 构建 wheel 包..."

# 使用独立的 Python 脚本生成 setup_package.py
echo "生成 setup_package.py..."
python3 create_setup_package.py

if [ $? -ne 0 ]; then
    echo "❌ 生成 setup_package.py 失败！"
    exit 1
fi

# 从 build 目录执行打包
echo ""
echo "切换到 build 目录执行打包..."
cd build
python3 setup_package.py bdist_wheel --dist-dir ../dist 2>&1 | tee ../packaging.log
cd ..

if [ $? -ne 0 ]; then
    echo "❌ Wheel 打包失败！"
    echo "详细错误请查看: packaging.log"
    exit 1
fi

# 检查打包日志中是否有 adding .so/.pyd 的输出
echo ""
echo "检查打包日志..."
adding_count=$(grep -c "adding.*\.\(so\|pyd\)" packaging.log || echo "0")

if [ "$adding_count" -gt 0 ]; then
    echo "✓ 发现 $adding_count 行 'adding' 二进制文件的记录"
    echo "示例："
    grep "adding.*\.\(so\|pyd\)" packaging.log | head -n 5 | sed 's/^/  /'
else
    echo "⚠️  警告：打包日志中没有发现 'adding .so/.pyd' 的记录"
    echo "这可能表示二进制文件未被包含到 wheel 包中"
    echo ""
    echo "请检查:"
    echo "  1. build/lib 目录是否有 .so/.pyd 文件"
    echo "  2. 运行: ./diagnose-build.sh"
fi

# 清理临时文件
rm -f build/setup_package.py

echo ""
echo "✓ Wheel 包构建成功！"

# ============ 步骤 7: 复制到上级 dist 目录 ============
if [ -d "../../../dist" ]; then
    echo ""
    echo "步骤 7: 复制到上级 dist 目录..."
    cp dist/*.whl ../../../dist/
    echo "✓ 已复制到 ../../../dist/"
fi

# ============ 验证构建结果 ============
echo ""
echo "=========================================="
echo "验证构建结果"
echo "=========================================="

# 检查源代码目录是否干净
so_in_source=$(find desktop_client -name "*.so" 2>/dev/null | wc -l | tr -d ' ')
if [ "$so_in_source" -eq 0 ]; then
    echo "✓ 源代码目录干净（无 .so 文件）"
else
    echo "⚠️  源代码目录中发现 ${so_in_source} 个 .so 文件"
fi

# 验证编译结果
echo ""
echo "编译结果统计："
echo "  - Cython 编译的 .so 文件: $total 个"

if [ -n "$PYARMOR_CMD" ]; then
    encrypted_count=$(find build/lib/desktop_client/drivers -name "*.py" 2>/dev/null | wc -l | tr -d ' ')
    echo "  - PyArmor 加密的文件: $encrypted_count 个"
fi

# 显示构建产物
echo ""
echo "构建产物位置："
echo "  - 编译文件: build/lib/desktop_client/"
echo "  - Wheel 包: dist/"
ls -lh dist/*.whl 2>/dev/null || true

# 关键验证：检查 wheel 包中的文件数量
echo ""
echo "=========================================="
echo "验证 Wheel 包内容"
echo "=========================================="

WHEEL_FILE=$(ls -t dist/*.whl | head -n 1)
if [ -f "$WHEEL_FILE" ]; then
    echo "检查文件: $WHEEL_FILE"
    
    # 统计 wheel 包中的文件
    whl_so_count=$(unzip -l "$WHEEL_FILE" 2>/dev/null | grep -c "\.so$" || echo "0")
    whl_pyd_count=$(unzip -l "$WHEEL_FILE" 2>/dev/null | grep -c "\.pyd$" || echo "0")
    whl_py_count=$(unzip -l "$WHEEL_FILE" 2>/dev/null | grep -c "\.py$" || echo "0")
    whl_total=$((whl_so_count + whl_pyd_count))
    
    echo ""
    echo "Wheel 包中的文件:"
    echo "  - .so 文件: $whl_so_count"
    echo "  - .pyd 文件: $whl_pyd_count"
    echo "  - .py 文件: $whl_py_count"
    echo "  - 二进制文件总数: $whl_total"
    
    if [ $whl_total -eq 0 ]; then
        echo ""
        echo "❌ 错误：Wheel 包中没有二进制文件！"
        echo ""
        echo "问题诊断："
        echo "  1. 检查 packaging.log 中的错误信息"
        echo "  2. 运行: ./diagnose-build.sh"
        echo "  3. 检查 build/lib 目录: find build/lib -name '*.so' | wc -l"
        echo ""
        echo "可能的原因："
        echo "  - package_data 配置未生效"
        echo "  - setuptools 版本问题（尝试: pip install --upgrade setuptools）"
        exit 1
    elif [ $whl_total -lt 50 ]; then
        echo ""
        echo "⚠️  警告：Wheel 包中的二进制文件数量偏少（$whl_total）"
        echo "预期应该有 100+ 个文件"
        echo ""
        echo "建议运行: ./verify-wheel-contents.sh"
    else
        echo ""
        echo "✅ Wheel 包内容看起来正常！"
    fi
    
    # 显示几个示例文件
    if [ $whl_so_count -gt 0 ]; then
        echo ""
        echo "示例 .so 文件（wheel 包中）:"
        unzip -l "$WHEEL_FILE" 2>/dev/null | grep "\.so$" | head -n 5 | awk '{print "  "$NF}'
    fi
    if [ $whl_pyd_count -gt 0 ]; then
        echo ""
        echo "示例 .pyd 文件（wheel 包中）:"
        unzip -l "$WHEEL_FILE" 2>/dev/null | grep "\.pyd$" | head -n 5 | awk '{print "  "$NF}'
    fi
fi

echo ""
echo "=========================================="
echo "✓ 混合编译完成！"
echo "=========================================="
echo ""
echo "目录状态："
echo "  - desktop_client/                        ← 源代码（干净）✅"
echo "  - build/lib/desktop_client/models/       ← Cython 编译 ✅"
echo "  - build/lib/desktop_client/runtime/      ← Cython 编译 ✅"
echo "  - build/lib/desktop_client/utils/        ← Cython 编译 ✅"
echo "  - build/lib/desktop_client/execute/      ← Cython 编译 ✅"
echo "  - build/lib/desktop_client/ext_modules/  ← Cython 编译 ✅"
echo "  - build/lib/desktop_client/clients/      ← Cython 编译 ✅"
echo "    └── callback/                          ← 保持原样（回调接口）⚠️"
echo "  - build/lib/desktop_client/communications/ ← Cython 编译 ✅"
echo "    └── observables/                       ← 保持原样（可观察对象）⚠️"
echo "  - build/lib/desktop_client/drivers/      ← PyArmor 加密 ✅"
echo "    └── automation_impl/uiautomation/      ← 保持原样（UI自动化）⚠️"
echo "  - dist/                                  ← wheel 包 ✅"
echo ""

