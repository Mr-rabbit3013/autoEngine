@echo off
setlocal enabledelayedexpansion

REM One-click setup for Node + Appium on Windows.
REM Usage: double click or run in cmd/powershell:
REM   setup_appium_env_win.bat

set "PROJECT_ROOT=%~dp0"
if "%PROJECT_ROOT:~-1%"=="\" set "PROJECT_ROOT=%PROJECT_ROOT:~0,-1%"

set "TOOLS_DIR=%PROJECT_ROOT%\.tools"
set "NODE_DIR=%TOOLS_DIR%\node"
set "NODE_EXE=%NODE_DIR%\node.exe"
set "NPM_GLOBAL=%PROJECT_ROOT%\.npm-global"
set "NPM_CACHE=%PROJECT_ROOT%\.npm-cache"
set "ANDROID_SDK_ROOT=%PROJECT_ROOT%\.android-sdk"
set "ANDROID_CMDLINE_ZIP=%TOOLS_DIR%\commandlinetools-win.zip"
set "ANDROID_CMDLINE_DIR=%ANDROID_SDK_ROOT%\cmdline-tools\latest"
set "ANDROID_SDKMANAGER=%ANDROID_CMDLINE_DIR%\bin\sdkmanager.bat"
set "ANDROID_PLATFORM=android-34"
set "ANDROID_BUILD_TOOLS=34.0.0"
set "ANDROID_PACKAGES=platform-tools platforms;%ANDROID_PLATFORM% build-tools;%ANDROID_BUILD_TOOLS%"

echo [INFO] PROJECT_ROOT=%PROJECT_ROOT%

if not exist "%TOOLS_DIR%" mkdir "%TOOLS_DIR%"
if not exist "%NPM_GLOBAL%" mkdir "%NPM_GLOBAL%"
if not exist "%NPM_CACHE%" mkdir "%NPM_CACHE%"
if not exist "%ANDROID_SDK_ROOT%" mkdir "%ANDROID_SDK_ROOT%"

REM Prefer project-local Node first; fallback to system Node.
if exist "%NODE_EXE%" (
  echo [INFO] Using project local node: %NODE_EXE%
  set "PATH=%NODE_DIR%;%PATH%"
) else (
  where node >nul 2>nul
  if errorlevel 1 (
    echo [ERROR] Node.js not found.
    echo [ERROR] Please install Node.js LTS first, or place portable node at:
    echo         %NODE_EXE%
    echo [ERROR] Download: https://nodejs.org/en/download
    exit /b 1
  )
)

where npm >nul 2>nul
if errorlevel 1 (
  echo [ERROR] npm not found. Please fix Node.js installation.
  exit /b 1
)

for /f "delims=" %%i in ('where node') do set "NODE_CURRENT=%%i"
echo [INFO] node path: %NODE_CURRENT%
node -v
npm -v

echo [INFO] Configure npm prefix/cache to project root...
npm config set prefix "%NPM_GLOBAL%"
npm config set cache "%NPM_CACHE%"

set "PATH=%NPM_GLOBAL%;%NPM_GLOBAL%\node_modules\.bin;%PATH%"

echo [INFO] Persist environment variables (user scope)...
setx AUTOENGINE_PROJECT_ROOT "%PROJECT_ROOT%" >nul
setx AUTOENGINE_NPM_PREFIX "%NPM_GLOBAL%" >nul
setx AUTOENGINE_NPM_CACHE "%NPM_CACHE%" >nul
setx NODE_PATH "%PROJECT_ROOT%\node_modules" >nul

echo [INFO] Install Appium and useful tools...
call npm install -g appium appium-doctor
if errorlevel 1 (
  echo [ERROR] Install appium/appium-doctor failed.
  exit /b 1
)

echo [INFO] Install Android driver: appium-uiautomator2-driver ...
call appium driver install uiautomator2
if errorlevel 1 (
  echo [WARN] appium driver install uiautomator2 failed. Try manual install later.
)

echo [INFO] Verify Appium installation...
call appium -v
call appium driver list --installed

echo [INFO] Prepare Android SDK command-line tools...
if not exist "%ANDROID_SDKMANAGER%" (
  echo [INFO] Android cmdline-tools not found. Downloading...
  powershell -NoProfile -ExecutionPolicy Bypass -Command ^
    "$ProgressPreference='SilentlyContinue';" ^
    "$url='https://dl.google.com/android/repository/commandlinetools-win-11076708_latest.zip';" ^
    "$out='%ANDROID_CMDLINE_ZIP%';" ^
    "Invoke-WebRequest -Uri $url -OutFile $out"
  if errorlevel 1 (
    echo [ERROR] Failed to download Android cmdline-tools.
    exit /b 1
  )

  echo [INFO] Extract Android cmdline-tools...
  if not exist "%ANDROID_SDK_ROOT%\cmdline-tools" mkdir "%ANDROID_SDK_ROOT%\cmdline-tools"
  powershell -NoProfile -ExecutionPolicy Bypass -Command ^
    "$zip='%ANDROID_CMDLINE_ZIP%';" ^
    "$dst='%ANDROID_SDK_ROOT%\cmdline-tools';" ^
    "Expand-Archive -Path $zip -DestinationPath $dst -Force"
  if errorlevel 1 (
    echo [ERROR] Failed to extract Android cmdline-tools.
    exit /b 1
  )

  if exist "%ANDROID_SDK_ROOT%\cmdline-tools\latest" rmdir /s /q "%ANDROID_SDK_ROOT%\cmdline-tools\latest"
  move "%ANDROID_SDK_ROOT%\cmdline-tools\cmdline-tools" "%ANDROID_SDK_ROOT%\cmdline-tools\latest" >nul
)

if not exist "%ANDROID_SDKMANAGER%" (
  echo [ERROR] sdkmanager not found: %ANDROID_SDKMANAGER%
  exit /b 1
)

set "PATH=%ANDROID_SDK_ROOT%\platform-tools;%ANDROID_SDK_ROOT%\emulator;%ANDROID_CMDLINE_DIR%\bin;%PATH%"

echo [INFO] Persist Android environment variables (user scope)...
setx ANDROID_HOME "%ANDROID_SDK_ROOT%" >nul
setx ANDROID_SDK_ROOT "%ANDROID_SDK_ROOT%" >nul

echo [INFO] Install Android SDK packages...
call "%ANDROID_SDKMANAGER%" --sdk_root="%ANDROID_SDK_ROOT%" %ANDROID_PACKAGES%
if errorlevel 1 (
  echo [WARN] sdkmanager install packages failed once, retrying after licenses...
)

echo [INFO] Accept Android SDK licenses...
(
for /l %%i in (1,1,30) do @echo y
) | call "%ANDROID_SDKMANAGER%" --sdk_root="%ANDROID_SDK_ROOT%" --licenses >nul

echo [INFO] Re-run Android SDK package installation...
call "%ANDROID_SDKMANAGER%" --sdk_root="%ANDROID_SDK_ROOT%" %ANDROID_PACKAGES%
if errorlevel 1 (
  echo [ERROR] Android SDK package installation failed.
  exit /b 1
)

echo [INFO] Android tools version check...
call adb version
call "%ANDROID_SDKMANAGER%" --sdk_root="%ANDROID_SDK_ROOT%" --list_installed

echo [INFO] Optional check: appium-doctor
call appium-doctor --android

echo.
echo [DONE] Appium + Android SDK environment setup finished.
echo [NOTE] If you changed PATH with setx previously, open a NEW terminal to apply.
exit /b 0

