@echo off
echo ========================================
echo 启动 Appium Server（带 Android SDK 环境变量）
echo ========================================
echo.

REM 设置 Android SDK 环境变量
set ANDROID_HOME=C:\Users\admin\AppData\Local\Android\Sdk
set ANDROID_SDK_ROOT=C:\Users\admin\AppData\Local\Android\Sdk

echo Android SDK 路径: %ANDROID_HOME%
echo.

REM 验证环境变量
if not exist "%ANDROID_HOME%" (
    echo [错误] Android SDK 路径不存在！
    pause
    exit /b 1
)

echo [成功] 环境变量已设置
echo.

REM 启动 Appium Server
echo 正在启动 Appium Server...
echo.
appium --address 127.0.0.1 --port 4723

pause
