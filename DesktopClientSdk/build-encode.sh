#!/usr/bin/env bash
# 使用 Pyarmor 加密 BeeDesktopClientSdk（与 build-encode.bat 等效的 shell 版本）
# 脚本所在目录为工作目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 兼容 macOS/Linux：优先 python3，无则用 python
if command -v python3 &>/dev/null; then
    PYTHON=python3
    PIP=pip3
elif command -v python &>/dev/null; then
    PYTHON=python
    PIP=pip
else
    echo "❌ 未找到 python 或 python3，请先安装 Python"
    exit 1
fi

echo "=========================================="
echo "开始使用 Pyarmor 加密 BeeDesktopClientSdk"
echo "=========================================="

# 检查 pyarmor 是否安装
if ! command -v pyarmor &>/dev/null; then
    echo "⚠️  未安装 Pyarmor，正在安装..."
    "$PIP" install pyarmor
fi

echo "✓ 使用 PyArmor:"
command -v pyarmor
pyarmor --version

# 清理旧文件
rm -rf encryptTemp encryptDist

echo "正在使用 PyArmor 加密指定的文件夹..."

# 创建加密工作目录（不污染源码）
echo "创建加密工作目录..."
mkdir -p encryptTemp/desktop_client

# 先生成「共享 runtime」，避免多次 pyarmor gen 产生不同 key 导致 RuntimeError: unauthorized use of script
RUNTIME_REF="$SCRIPT_DIR/build/pyarmor_shared_runtime"
rm -rf "$RUNTIME_REF"
echo "生成共享 PyArmor 运行时（所有加密脚本共用同一 key）..."
pyarmor gen runtime -O "$RUNTIME_REF"
if [ ! -d "$RUNTIME_REF/pyarmor_runtime_000000" ]; then
    echo "❌ 共享 runtime 生成失败，未找到 pyarmor_runtime_000000"
    exit 1
fi
echo "  ✓ 共享 runtime: $RUNTIME_REF"

# 加密 drivers 目录（排除 uiautomation 和 automation_impl 下的大文件）
echo "  - 加密 drivers/ (排除 uiautomation 和 automation_impl 大文件)"
rm -rf temp_drivers_work
mkdir -p temp_drivers_work
cp -r desktop_client/drivers/* temp_drivers_work/ 2>/dev/null || true
rm -rf temp_drivers_work/automation_impl/uiautomation 2>/dev/null || true
# 排除 automation_impl 下的大文件（PyArmor 试用版限制）
rm -f temp_drivers_work/automation_impl/automator_client_impl.py 2>/dev/null || true
rm -f temp_drivers_work/automation_impl/drivers_context_impl.py 2>/dev/null || true
echo "    ✓ 已排除大文件（避免 PyArmor 试用版限制）"

pyarmor gen --recursive --use-runtime "$RUNTIME_REF" --output temp_encrypted temp_drivers_work 2>/dev/null || true

# 复制加密后的文件（必须先创建目标目录）
mkdir -p encryptTemp/desktop_client/drivers
if [ -d "temp_encrypted/temp_drivers_work" ]; then
    cp -r temp_encrypted/temp_drivers_work/* encryptTemp/desktop_client/drivers/
elif [ -d "temp_encrypted/drivers" ]; then
    cp -r temp_encrypted/drivers/* encryptTemp/desktop_client/drivers/
elif ls temp_encrypted/*.py 1>/dev/null 2>&1; then
    cp temp_encrypted/*.py encryptTemp/desktop_client/drivers/
else
    for f in temp_encrypted/*.py temp_encrypted/*/; do
        [ -e "$f" ] && cp -r "$f" encryptTemp/desktop_client/drivers/
    done
fi

# 使用共享 runtime（所有子目录共用同一 key）
cp -r "$RUNTIME_REF/pyarmor_runtime_000000" encryptTemp/desktop_client/
echo "      ✓ 已复制共享运行时到顶层"
mkdir -p encryptTemp/desktop_client/drivers
cp -r "$RUNTIME_REF/pyarmor_runtime_000000" encryptTemp/desktop_client/drivers/
mkdir -p encryptTemp/desktop_client/drivers/automation_impl
cp -r "$RUNTIME_REF/pyarmor_runtime_000000" encryptTemp/desktop_client/drivers/automation_impl/
echo "      ✓ 已复制运行时到 drivers/ 与 automation_impl/"

rm -rf temp_encrypted temp_drivers_work

# 复制未加密的 uiautomation
if [ -d "desktop_client/drivers/automation_impl/uiautomation" ]; then
    mkdir -p encryptTemp/desktop_client/drivers/automation_impl
    cp -r desktop_client/drivers/automation_impl/uiautomation encryptTemp/desktop_client/drivers/automation_impl/
    echo "    ✓ 已保留 uiautomation/ 未加密"
fi

# 复制未加密的大文件（避免 PyArmor 试用版限制）
if [ -f "desktop_client/drivers/automation_impl/automator_client_impl.py" ]; then
    mkdir -p encryptTemp/desktop_client/drivers/automation_impl
    cp desktop_client/drivers/automation_impl/automator_client_impl.py encryptTemp/desktop_client/drivers/automation_impl/
    echo "    ✓ 已保留 automator_client_impl.py 未加密（文件过大）"
fi
if [ -f "desktop_client/drivers/automation_impl/drivers_context_impl.py" ]; then
    mkdir -p encryptTemp/desktop_client/drivers/automation_impl
    cp desktop_client/drivers/automation_impl/drivers_context_impl.py encryptTemp/desktop_client/drivers/automation_impl/
    echo "    ✓ 已保留 drivers_context_impl.py 未加密（文件过大）"
fi

# 加密 clients 目录（排除 callback）
echo "  - 加密 clients/ (排除 callback)"
rm -rf temp_clients_work
mkdir -p temp_clients_work
cp -r desktop_client/clients/* temp_clients_work/ 2>/dev/null || true
rm -rf temp_clients_work/callback 2>/dev/null || true

pyarmor gen --recursive --use-runtime "$RUNTIME_REF" --output temp_encrypted temp_clients_work 2>/dev/null || true

mkdir -p encryptTemp/desktop_client/clients
if [ -d "temp_encrypted/temp_clients_work" ]; then
    cp -r temp_encrypted/temp_clients_work/* encryptTemp/desktop_client/clients/
elif [ -d "temp_encrypted/clients" ]; then
    cp -r temp_encrypted/clients/* encryptTemp/desktop_client/clients/
elif ls temp_encrypted/*.py 1>/dev/null 2>&1; then
    cp temp_encrypted/*.py encryptTemp/desktop_client/clients/
else
    for f in temp_encrypted/*.py temp_encrypted/*/; do
        [ -e "$f" ] && cp -r "$f" encryptTemp/desktop_client/clients/
    done
fi
cp -r "$RUNTIME_REF/pyarmor_runtime_000000" encryptTemp/desktop_client/clients/

rm -rf temp_encrypted temp_clients_work

# 复制未加密的 callback
if [ -d "desktop_client/clients/callback" ]; then
    mkdir -p encryptTemp/desktop_client/clients
    cp -r desktop_client/clients/callback encryptTemp/desktop_client/clients/
    echo "    ✓ 已保留 callback/ 未加密"
fi

# 加密 communications 目录（排除 observables）
echo "  - 加密 communications/ (排除 observables)"
rm -rf temp_communications_work
mkdir -p temp_communications_work
cp -r desktop_client/communications/* temp_communications_work/ 2>/dev/null || true
rm -rf temp_communications_work/observables 2>/dev/null || true

pyarmor gen --recursive --use-runtime "$RUNTIME_REF" --output temp_encrypted temp_communications_work 2>/dev/null || true

mkdir -p encryptTemp/desktop_client/communications
if [ -d "temp_encrypted/temp_communications_work" ]; then
    cp -r temp_encrypted/temp_communications_work/* encryptTemp/desktop_client/communications/
elif [ -d "temp_encrypted/communications" ]; then
    cp -r temp_encrypted/communications/* encryptTemp/desktop_client/communications/
elif ls temp_encrypted/*.py 1>/dev/null 2>&1; then
    cp temp_encrypted/*.py encryptTemp/desktop_client/communications/
else
    # --use-runtime 时部分版本可能把 .py 直接输出到 temp_encrypted 根目录
    for f in temp_encrypted/*.py temp_encrypted/*/; do
        [ -e "$f" ] && cp -r "$f" encryptTemp/desktop_client/communications/
    done
fi
cp -r "$RUNTIME_REF/pyarmor_runtime_000000" encryptTemp/desktop_client/communications/

rm -rf temp_encrypted temp_communications_work

# 复制未加密的 observables
if [ -d "desktop_client/communications/observables" ]; then
    mkdir -p encryptTemp/desktop_client/communications
    cp -r desktop_client/communications/observables encryptTemp/desktop_client/communications/
    echo "    ✓ 已保留 observables/ 未加密"
fi

# 加密其他目录
for d in api client_context enums error execute ext_modules listeners logger models utils; do
    if [ -d "desktop_client/$d" ]; then
        echo "  - 加密 $d/"
        rm -rf temp_encrypted
        pyarmor gen --recursive --use-runtime "$RUNTIME_REF" --output temp_encrypted "desktop_client/$d" 2>/dev/null || true

        if [ -d "temp_encrypted/$d" ]; then
            cp -r "temp_encrypted/$d" "encryptTemp/desktop_client/"
            mkdir -p "encryptTemp/desktop_client/$d"
            cp -r "$RUNTIME_REF/pyarmor_runtime_000000" "encryptTemp/desktop_client/$d/"
            echo "      ✓ 已复制运行时到 $d/"
        fi
        rm -rf temp_encrypted
    fi
done

# 加密顶层核心文件
echo "  - 加密顶层核心文件..."
TOP_FILES="__init__.py __main__.py cloud_engine_core.py cloud_engine_context.py cloud_engine_config.py robot_launcher.py"
for f in $TOP_FILES; do
    if [ -f "desktop_client/$f" ]; then
        echo "    加密 $f"
        rm -rf temp_encrypted
        pyarmor gen --use-runtime "$RUNTIME_REF" --output temp_encrypted "desktop_client/$f" 2>/dev/null || true

        if [ -f "temp_encrypted/$f" ]; then
            cp "temp_encrypted/$f" "encryptTemp/desktop_client/$f"
            # 修复导入路径：from pyarmor_runtime_ -> from .pyarmor_runtime_
            if sed --version 2>/dev/null | grep -q GNU; then
                sed -i 's/from pyarmor_runtime_/from .pyarmor_runtime_/g' "encryptTemp/desktop_client/$f"
            else
                sed -i.bak 's/from pyarmor_runtime_/from .pyarmor_runtime_/g' "encryptTemp/desktop_client/$f" && rm -f "encryptTemp/desktop_client/$f.bak"
            fi
            echo "      ✓ 修复导入: $f"
        fi
        rm -rf temp_encrypted
    fi
done

# 修复 PyArmor 导入路径
echo ""
echo "修复 PyArmor 导入路径..."
fixed_count=0

for d in api client_context clients communications drivers enums error execute ext_modules listeners logger models utils; do
    if [ -d "encryptTemp/desktop_client/$d" ]; then
        while IFS= read -r -d '' pyfile; do
            if grep -q "from pyarmor_runtime_" "$pyfile" 2>/dev/null; then
                if sed --version 2>/dev/null | grep -q GNU; then
                    sed -i 's/from pyarmor_runtime_/from .pyarmor_runtime_/g' "$pyfile"
                else
                    sed -i.bak 's/from pyarmor_runtime_/from .pyarmor_runtime_/g' "$pyfile" && rm -f "${pyfile}.bak"
                fi
                echo "  ✓ 修复: $pyfile"
                ((fixed_count++)) || true
            fi
        done < <(find "encryptTemp/desktop_client/$d" -name "*.py" -print0 2>/dev/null)
    fi
done

if [ "$fixed_count" -gt 0 ]; then
    echo ""
    echo "  ✅ 共修复 $fixed_count 个文件的导入路径"
else
    echo "  ⚠️  未找到需要修复的文件"
fi

# 复制 runtime 帮助模块
echo ""
echo "复制 runtime 帮助模块..."
if [ -d "desktop_client/runtime" ]; then
    cp -r desktop_client/runtime encryptTemp/desktop_client/
    echo "  ✓ 已复制 runtime 帮助模块"
fi

# 向所有含加密 .py 的子目录复制 PyArmor 运行时（解决 webdriver_impl 等子包 from .pyarmor_runtime_000000 找不到的问题）
echo ""
echo "向所有加密子包目录复制 PyArmor 运行时..."
find encryptTemp/desktop_client -type d ! -path "*pyarmor_runtime_000000*" | while read -r d; do
    [ -z "$d" ] && continue
    if [ ! -d "$d/pyarmor_runtime_000000" ] && ls "$d"/*.py 1>/dev/null 2>&1; then
        cp -r "$RUNTIME_REF/pyarmor_runtime_000000" "$d/"
        echo "  ✓ $d"
    fi
done
echo "  ✓ 子包 runtime 复制完成"

# 将加密后的代码移到 encryptDist
echo ""
echo "移动加密代码到 encryptDist..."
mv encryptTemp encryptDist

# 使用打包脚本打包
echo ""
echo "使用打包脚本打包..."
"$PYTHON" scripts/build_pyarmor_runtime_wheel.py

if [ $? -ne 0 ]; then
    echo "❌ 打包失败！"
    exit 1
fi

# 验证 wheel 包
echo ""
echo "验证 wheel 包内容..."

for whl in dist/*.whl; do
    [ -e "$whl" ] || continue
    echo "  检查: $whl"
    echo ""
    echo "  检查 PyArmor 运行时二进制文件..."
    "$PYTHON" -c "
import zipfile
import sys
whl_path = '''$whl'''
z = zipfile.ZipFile(whl_path)
files = [f for f in z.namelist() if 'pyarmor_runtime_' in f and (f.endswith('.pyd') or f.endswith('.so') or f.endswith('.dylib'))]
print('找到', len(files), '个二进制文件')
for f in files:
    print(' ', f)
if not files:
    print('  ❌ 未找到运行时二进制文件！')
"
done

# 打包 bee-robot-starter
echo ""
echo "=========================================="
echo "打包 bee-robot-starter 启动器包"
echo "=========================================="
if [ -d "robot_start" ]; then
    echo "正在打包 bee-robot-starter..."
    if "$PYTHON" setup_robot_start.py bdist_wheel --dist-dir dist; then
        echo "✓ bee-robot-starter 打包成功"
        for whl in dist/bee-robot-starter-*.whl; do
            [ -e "$whl" ] && echo "  生成: $whl"
        done
    else
        echo "⚠️  bee-robot-starter 打包失败，但继续执行..."
    fi
else
    echo "⚠️  robot_start 目录不存在，跳过 bee-robot-starter 打包"
fi

# 打包 bee-uiautomation
echo ""
echo "=========================================="
echo "打包 bee-uiautomation UI自动化包"
echo "=========================================="
if [ -d "desktop_client/drivers/automation_impl/uiautomation" ]; then
    echo "正在打包 bee-uiautomation..."
    if "$PYTHON" setup_uiautomation.py bdist_wheel --dist-dir dist; then
        echo "✓ bee-uiautomation 打包成功"
        for whl in dist/bee-uiautomation-*.whl; do
            [ -e "$whl" ] && echo "  生成: $whl"
        done
    else
        echo "⚠️  bee-uiautomation 打包失败，但继续执行..."
    fi
else
    echo "⚠️  uiautomation 目录不存在，跳过 bee-uiautomation 打包"
fi

# 清理临时文件
echo ""
echo "清理临时文件..."
rm -rf bkAutoRobot.egg-info bee_robot_starter.egg-info bee_uiautomation.egg-info build encryptTemp

echo ""
echo "=========================================="
echo "BeeDesktopClientSdk Pyarmor 加密构建完成"
echo "=========================================="
echo ""
echo "输出文件:"
echo "  - 加密代码: encryptDist/desktop_client/"
echo "  - Wheel 包: dist/"
echo ""

# 列出所有生成的 wheel 包
echo "生成的 Wheel 包:"
package_count=0
for whl in dist/*.whl; do
    if [ -e "$whl" ]; then
        echo "  ✓ $whl"
        ((package_count++)) || true
    fi
done

if [ "$package_count" -eq 0 ]; then
    echo "  ⚠️  未找到任何 wheel 包"
else
    echo ""
    echo "  共生成 $package_count 个 wheel 包"
fi

echo ""
echo "源码未被修改，所有临时文件已清理完毕！"
echo ""
