@echo off
chcp 65001 >nul
echo ========================================
echo Appium 自动化测试 - 一键启动
echo ========================================
echo.
echo 提示: 此脚本会:
echo   1. 设置 Android SDK 环境变量
echo   2. 检查设备连接
echo   3. 自动启动 Appium Server
echo   4. 运行自动化测试
echo.
pause

REM 设置 Android SDK 环境变量
set ANDROID_HOME=C:\Users\admin\AppData\Local\Android\Sdk
set ANDROID_SDK_ROOT=C:\Users\admin\AppData\Local\Android\Sdk

echo.
echo [1/4] 配置环境变量
echo   ANDROID_HOME=%ANDROID_HOME%
echo   ANDROID_SDK_ROOT=%ANDROID_SDK_ROOT%
echo.

REM 验证 SDK 路径
if not exist "%ANDROID_HOME%" (
    echo [错误] Android SDK 路径不存在！
    echo 请检查路径是否正确
    echo.
    pause
    exit /b 1
)
echo [成功] Android SDK 路径验证通过
echo.

REM 检查 adb 是否可用
echo [2/4] 检查 ADB...
where adb >nul 2>&1
if %errorlevel% neq 0 (
    echo [警告] ADB 不可用
    echo 请确保已将 %ANDROID_HOME%\platform-tools 添加到系统 PATH
    echo 或者将 ADB 所在目录添加到 PATH 环境变量
    echo.
    pause
) else (
    echo [成功] ADB 可用
    echo.
    echo 已连接的设备:
    adb devices
)
echo.

REM 检查 Python 是否可用
echo [3/4] 检查 Python...
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] Python 不可用！
    echo 请先安装 Python 并添加到 PATH
    echo.
    pause
    exit /b 1
)
echo [成功] Python 可用
python --version
echo.

REM 切换到项目目录
echo [4/4] 启动测试...
echo.
echo 正在运行测试脚本，请稍候...
echo ========================================
echo.

cd /d "%~dp0.."

REM 运行 Python 测试脚本
python DesktopClientSdk\tests\appium_taobao_test.py

REM 检查 Python 脚本的退出码
if %errorlevel% neq 0 (
    echo.
    echo ========================================
    echo [完成] 测试结束（可能有错误）
    echo ========================================
) else (
    echo.
    echo ========================================
    echo [完成] 测试成功完成！
    echo ========================================
)

echo.
echo 按任意键退出...
pause >nul
