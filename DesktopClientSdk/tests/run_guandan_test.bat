@echo off
chcp 65001 >nul
echo.
echo ============================================
echo   同城游掼蛋 - Appium 自动化测试
echo ============================================
echo.
echo 此脚本将会:
echo   1. 设置 Android SDK 环境变量
echo   2. 检查手机连接
echo   3. 启动 Appium Server
echo   4. 运行自动化测试
echo.
pause
echo.

REM 设置环境变量
set ANDROID_HOME=C:\Users\admin\AppData\Local\Android\Sdk
set ANDROID_SDK_ROOT=C:\Users\admin\AppData\Local\Android\Sdk
set PATH=%ANDROID_HOME%\platform-tools;%PATH%

echo [1/3] 环境变量已设置
echo   ANDROID_HOME=%ANDROID_HOME%
echo.

REM 检查设备
echo [2/3] 检查设备连接...
adb devices
echo.

REM 运行测试
echo [3/3] 开始测试...
echo.
echo ============================================
echo.

cd /d "%~dp0"
python test_guandan_simple.py

echo.
echo ============================================
echo 测试完成
echo ============================================
echo.
pause
