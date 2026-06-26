@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
echo ==========================================
echo 开始使用 Pyarmor 加密 BeeDesktopClientSdk
echo ==========================================

REM 检查 pyarmor 是否安装
where pyarmor >nul 2>nul
if %errorlevel% neq 0 (
    echo ⚠️  未安装 Pyarmor，正在安装...
    pip install pyarmor
)

echo ✓ 使用 PyArmor:
where pyarmor
pyarmor --version

REM 清理旧文件
if exist encryptTemp rmdir /s /q encryptTemp
if exist encryptDist rmdir /s /q encryptDist

echo 正在使用 Pyarmor 加密指定的文件夹...

REM 创建加密工作目录（不污染源码）
echo 创建加密工作目录...
mkdir encryptTemp
mkdir encryptTemp\desktop_client

REM 定义需要加密的文件夹列表
set ENCRYPT_DIRS=api client_context clients communications drivers enums error execute ext_modules listeners logger models utils

echo 加密核心模块...

REM 保存顶层 pyarmor_runtime_000000 源目录（第一次加密时）
set SAVED_RUNTIME_SRC=

REM 加密 drivers 目录（排除 uiautomation 和 automation_impl 下的大文件）
echo   - 加密 drivers/ (排除 uiautomation 和 automation_impl 大文件)
if exist temp_drivers_work rmdir /s /q temp_drivers_work
mkdir temp_drivers_work
xcopy /E /I /Y desktop_client\drivers\* temp_drivers_work\ >nul 2>nul
if exist temp_drivers_work\automation_impl\uiautomation rmdir /s /q temp_drivers_work\automation_impl\uiautomation
REM 排除 automation_impl 下的大文件（PyArmor 试用版限制）
if exist temp_drivers_work\automation_impl\automator_client_impl.py del /q temp_drivers_work\automation_impl\automator_client_impl.py
if exist temp_drivers_work\automation_impl\drivers_context_impl.py del /q temp_drivers_work\automation_impl\drivers_context_impl.py
echo     ✓ 已排除大文件（避免 PyArmor 试用版限制）

pyarmor gen --recursive --output temp_encrypted temp_drivers_work 2>nul

REM 复制加密后的文件
if exist temp_encrypted\temp_drivers_work (
    xcopy /E /I /Y temp_encrypted\temp_drivers_work\* encryptTemp\desktop_client\drivers >nul
) else if exist temp_encrypted\drivers (
    xcopy /E /I /Y temp_encrypted\drivers encryptTemp\desktop_client\drivers >nul
) else (
    REM 如果输出在 . 目录下，直接复制文件
    if exist temp_encrypted\*.py (
        mkdir encryptTemp\desktop_client\drivers 2>nul
        xcopy /Y temp_encrypted\*.py encryptTemp\desktop_client\drivers\ >nul
    )
)

REM 保存第一次的 pyarmor_runtime_000000
if "!SAVED_RUNTIME_SRC!"=="" (
    if exist temp_encrypted\pyarmor_runtime_000000 (
        xcopy /E /I /Y temp_encrypted\pyarmor_runtime_000000 encryptTemp\desktop_client\pyarmor_runtime_000000 >nul
        set SAVED_RUNTIME_SRC=encryptTemp\desktop_client\pyarmor_runtime_000000
        echo       ✓ 已保存顶层 PyArmor 运行时
    )
)

REM 如果 drivers 内有 runtime，也需要复制
if exist temp_encrypted\pyarmor_runtime_000000 (
    if not exist encryptTemp\desktop_client\drivers\pyarmor_runtime_000000 (
        xcopy /E /I /Y temp_encrypted\pyarmor_runtime_000000 encryptTemp\desktop_client\drivers\pyarmor_runtime_000000 >nul
    )
    REM 同时复制到 automation_impl 目录（automation_impl 下的文件需要它）
    if exist encryptTemp\desktop_client\drivers\pyarmor_runtime_000000 (
        if not exist encryptTemp\desktop_client\drivers\automation_impl\pyarmor_runtime_000000 (
            mkdir encryptTemp\desktop_client\drivers\automation_impl 2>nul
            xcopy /E /I /Y encryptTemp\desktop_client\drivers\pyarmor_runtime_000000 encryptTemp\desktop_client\drivers\automation_impl\pyarmor_runtime_000000 >nul
            echo       ✓ 已复制运行时到 automation_impl/
        )
    )
)

rmdir /s /q temp_encrypted
rmdir /s /q temp_drivers_work

REM 复制未加密的 uiautomation
if exist desktop_client\drivers\automation_impl\uiautomation (
    mkdir encryptTemp\desktop_client\drivers\automation_impl 2>nul
    xcopy /E /I /Y desktop_client\drivers\automation_impl\uiautomation encryptTemp\desktop_client\drivers\automation_impl\uiautomation >nul
    echo     ✓ 已保留 uiautomation/ 未加密
)

REM 复制未加密的大文件（避免 PyArmor 试用版限制）
if exist desktop_client\drivers\automation_impl\automator_client_impl.py (
    mkdir encryptTemp\desktop_client\drivers\automation_impl 2>nul
    copy /Y desktop_client\drivers\automation_impl\automator_client_impl.py encryptTemp\desktop_client\drivers\automation_impl\automator_client_impl.py >nul
    echo     ✓ 已保留 automator_client_impl.py 未加密（文件过大）
)
if exist desktop_client\drivers\automation_impl\drivers_context_impl.py (
    mkdir encryptTemp\desktop_client\drivers\automation_impl 2>nul
    copy /Y desktop_client\drivers\automation_impl\drivers_context_impl.py encryptTemp\desktop_client\drivers\automation_impl\drivers_context_impl.py >nul
    echo     ✓ 已保留 drivers_context_impl.py 未加密（文件过大）
)

REM 加密 clients 目录（排除 callback）
echo   - 加密 clients/ (排除 callback)
if exist temp_clients_work rmdir /s /q temp_clients_work
mkdir temp_clients_work
xcopy /E /I /Y desktop_client\clients\* temp_clients_work\ >nul 2>nul
if exist temp_clients_work\callback rmdir /s /q temp_clients_work\callback

pyarmor gen --recursive --output temp_encrypted temp_clients_work 2>nul

REM 复制加密后的文件
if exist temp_encrypted\temp_clients_work (
    xcopy /E /I /Y temp_encrypted\temp_clients_work\* encryptTemp\desktop_client\clients >nul
) else if exist temp_encrypted\clients (
    xcopy /E /I /Y temp_encrypted\clients encryptTemp\desktop_client\clients >nul
) else (
    REM 如果输出在 . 目录下，直接复制文件
    if exist temp_encrypted\*.py (
        mkdir encryptTemp\desktop_client\clients 2>nul
        xcopy /Y temp_encrypted\*.py encryptTemp\desktop_client\clients\ >nul
    )
)

REM 如果 clients 内有 runtime，也需要复制
if exist temp_encrypted\pyarmor_runtime_000000 (
    if not exist encryptTemp\desktop_client\clients\pyarmor_runtime_000000 (
        xcopy /E /I /Y temp_encrypted\pyarmor_runtime_000000 encryptTemp\desktop_client\clients\pyarmor_runtime_000000 >nul
    )
)

rmdir /s /q temp_encrypted
rmdir /s /q temp_clients_work

REM 复制未加密的 callback
if exist desktop_client\clients\callback (
    mkdir encryptTemp\desktop_client\clients 2>nul
    xcopy /E /I /Y desktop_client\clients\callback encryptTemp\desktop_client\clients\callback >nul
    echo     ✓ 已保留 callback/ 未加密
)

REM 加密 communications 目录（排除 observables）
echo   - 加密 communications/ (排除 observables)
if exist temp_communications_work rmdir /s /q temp_communications_work
mkdir temp_communications_work
xcopy /E /I /Y desktop_client\communications\* temp_communications_work\ >nul 2>nul
if exist temp_communications_work\observables rmdir /s /q temp_communications_work\observables

pyarmor gen --recursive --output temp_encrypted temp_communications_work 2>nul

REM 复制加密后的文件
if exist temp_encrypted\temp_communications_work (
    xcopy /E /I /Y temp_encrypted\temp_communications_work\* encryptTemp\desktop_client\communications >nul
) else if exist temp_encrypted\communications (
    xcopy /E /I /Y temp_encrypted\communications encryptTemp\desktop_client\communications >nul
) else (
    REM 如果输出在 . 目录下，直接复制文件
    if exist temp_encrypted\*.py (
        mkdir encryptTemp\desktop_client\communications 2>nul
        xcopy /Y temp_encrypted\*.py encryptTemp\desktop_client\communications\ >nul
    )
)

REM 如果 communications 内有 runtime，也需要复制
if exist temp_encrypted\pyarmor_runtime_000000 (
    if not exist encryptTemp\desktop_client\communications\pyarmor_runtime_000000 (
        xcopy /E /I /Y temp_encrypted\pyarmor_runtime_000000 encryptTemp\desktop_client\communications\pyarmor_runtime_000000 >nul
    )
)

rmdir /s /q temp_encrypted
rmdir /s /q temp_communications_work

REM 复制未加密的 observables
if exist desktop_client\communications\observables (
    mkdir encryptTemp\desktop_client\communications 2>nul
    xcopy /E /I /Y desktop_client\communications\observables encryptTemp\desktop_client\communications\observables >nul
    echo     ✓ 已保留 observables/ 未加密
)

REM 加密其他目录
for %%d in (api client_context enums error execute ext_modules listeners logger models utils) do (
    if exist desktop_client\%%d (
        echo   - 加密 %%d/
        if exist temp_encrypted rmdir /s /q temp_encrypted
        pyarmor gen --recursive --output temp_encrypted desktop_client\%%d 2>nul
        
        if exist temp_encrypted\%%d (
            xcopy /E /I /Y temp_encrypted\%%d encryptTemp\desktop_client\%%d >nul
            
            REM 如果该目录内有 runtime，也需要复制
            if exist temp_encrypted\pyarmor_runtime_000000 (
                if not exist encryptTemp\desktop_client\%%d\pyarmor_runtime_000000 (
                    xcopy /E /I /Y temp_encrypted\pyarmor_runtime_000000 encryptTemp\desktop_client\%%d\pyarmor_runtime_000000 >nul
                    echo       ✓ 已复制运行时到 %%d/
                )
            )
        )
        rmdir /s /q temp_encrypted
    )
)

REM 加密顶层核心文件
echo   - 加密顶层核心文件...
for %%f in (__init__.py __main__.py cloud_engine_core.py cloud_engine_context.py cloud_engine_config.py robot_launcher.py) do (
    if exist desktop_client\%%f (
        echo     加密 %%f
        if exist temp_encrypted rmdir /s /q temp_encrypted
        pyarmor gen --output temp_encrypted desktop_client\%%f 2>nul
        
        if exist temp_encrypted\%%f (
            copy /Y temp_encrypted\%%f encryptTemp\desktop_client\%%f >nul
            
            REM 修复导入路径
            powershell -Command "(Get-Content encryptTemp\desktop_client\%%f) -replace 'from pyarmor_runtime_', 'from .pyarmor_runtime_' | Set-Content encryptTemp\desktop_client\%%f"
            echo       ✓ 修复导入: %%f
        )
        rmdir /s /q temp_encrypted
    )
)

REM 修复 PyArmor 导入路径
echo.
echo 修复 PyArmor 导入路径...
set fixed_count=0

for %%d in (api client_context clients communications drivers enums error execute ext_modules listeners logger models utils) do (
    if exist encryptTemp\desktop_client\%%d (
        for /r encryptTemp\desktop_client\%%d %%f in (*.py) do (
            findstr /C:"from pyarmor_runtime_" "%%f" >nul 2>nul
            if !errorlevel! equ 0 (
                powershell -Command "(Get-Content '%%f') -replace 'from pyarmor_runtime_', 'from .pyarmor_runtime_' | Set-Content '%%f'"
                echo   ✓ 修复: %%f
                set /a fixed_count+=1
            )
        )
    )
)

if %fixed_count% gtr 0 (
    echo.
    echo   ✅ 共修复 %fixed_count% 个文件的导入路径
) else (
    echo   ⚠️  未找到需要修复的文件
)

REM 复制 runtime 帮助模块
echo.
echo 复制 runtime 帮助模块...
if exist desktop_client\runtime (
    xcopy /E /I /Y desktop_client\runtime encryptTemp\desktop_client\runtime >nul
    echo   ✓ 已复制 runtime 帮助模块
)

REM 将加密后的代码移到 encryptDist
echo.
echo 移动加密代码到 encryptDist...
move encryptTemp encryptDist >nul

REM 使用打包脚本打包
echo.
echo 使用打包脚本打包...
python scripts\build_pyarmor_runtime_wheel.py

if %errorlevel% neq 0 (
    echo ❌ 打包失败！
    exit /b 1
)

REM 验证 wheel 包
echo.
echo 验证 wheel 包内容...

for %%f in (dist\*.whl) do (
    echo   检查: %%f
    
    REM 检查 PyArmor 运行时
    echo.
    echo   检查 PyArmor 运行时二进制文件...
    python -c "import zipfile; z=zipfile.ZipFile(r'%%f'); files=[f for f in z.namelist() if 'pyarmor_runtime_' in f and (f.endswith('.pyd') or f.endswith('.so') or f.endswith('.dylib'))]; print(f'找到 {len(files)} 个二进制文件'); [print(f'  {f}') for f in files] if files else print('  ❌ 未找到运行时二进制文件！')"
)

REM 打包 bee-robot-starter
echo.
echo ==========================================
echo 打包 bee-robot-starter 启动器包
echo ==========================================
if exist robot_start (
    echo 正在打包 bee-robot-starter...
    python setup_robot_start.py bdist_wheel --dist-dir dist
    set PACKAGE_ERROR=!errorlevel!
    
    if !PACKAGE_ERROR! neq 0 (
        echo ⚠️  bee-robot-starter 打包失败，但继续执行...
    ) else (
        echo ✓ bee-robot-starter 打包成功
        REM 列出生成的包
        for %%f in (dist\bee-robot-starter-*.whl) do (
            echo   生成: %%f
        )
    )
) else (
    echo ⚠️  robot_start 目录不存在，跳过 bee-robot-starter 打包
)

REM 打包 bee-uiautomation
echo.
echo ==========================================
echo 打包 bee-uiautomation UI自动化包
echo ==========================================
if exist desktop_client\drivers\automation_impl\uiautomation (
    echo 正在打包 bee-uiautomation...
    python setup_uiautomation.py bdist_wheel --dist-dir dist
    set PACKAGE_ERROR=!errorlevel!
    
    if !PACKAGE_ERROR! neq 0 (
        echo ⚠️  bee-uiautomation 打包失败，但继续执行...
    ) else (
        echo ✓ bee-uiautomation 打包成功
        REM 列出生成的包
        for %%f in (dist\bee-uiautomation-*.whl) do (
            echo   生成: %%f
        )
    )
) else (
    echo ⚠️  uiautomation 目录不存在，跳过 bee-uiautomation 打包
)

REM 清理临时文件
echo.
echo 清理临时文件...
if exist bkAutoRobot.egg-info rmdir /s /q bkAutoRobot.egg-info
if exist bee_robot_starter.egg-info rmdir /s /q bee_robot_starter.egg-info
if exist bee_uiautomation.egg-info rmdir /s /q bee_uiautomation.egg-info
if exist build rmdir /s /q build
if exist encryptTemp rmdir /s /q encryptTemp

echo.
echo ==========================================
echo BeeDesktopClientSdk Pyarmor 加密构建完成
echo ==========================================
echo.
echo 输出文件:
echo   - 加密代码: encryptDist\desktop_client\
echo   - Wheel 包: dist\
echo.

REM 列出所有生成的 wheel 包
echo 生成的 Wheel 包:
set PACKAGE_COUNT=0
for %%f in (dist\*.whl) do (
    echo   ✓ %%f
    set /a PACKAGE_COUNT+=1
)

if !PACKAGE_COUNT! equ 0 (
    echo   ⚠️  未找到任何 wheel 包
) else (
    echo.
    echo   共生成 !PACKAGE_COUNT! 个 wheel 包
)

echo.
echo 源码未被修改，所有临时文件已清理完毕！
echo.

