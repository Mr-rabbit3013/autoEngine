@echo off
REM 混合编译脚本 - Cython编译 + PyArmor加密
REM - models/, runtime/, utils/, execute/, ext_modules/, clients/, communications/ 用 Cython 编译成 .pyd
REM - drivers/ 用 PyArmor 加密
REM - 其他保持原样

setlocal enabledelayedexpansion

echo ==========================================
echo 开始混合编译 Desktop Client SDK
echo   - Cython 编译: models, runtime, utils, execute, ext_modules, clients, communications
echo   - PyArmor 加密: drivers
echo ==========================================
echo.

REM ============ 步骤 1: 清理旧的构建文件 ============
echo 步骤 1: 清理旧的构建文件...
if exist build rd /s /q build
if exist dist rd /s /q dist
if exist *.egg-info rd /s /q *.egg-info

REM 清理源代码目录中的编译产物
for /r desktop_client %%f in (*.pyd) do del "%%f" 2>nul
for /r desktop_client %%f in (*.c) do del "%%f" 2>nul
for /r desktop_client %%f in (*.cpp) do del "%%f" 2>nul

echo [32m%ESC%[0mCleaning completed
echo.

REM ============ 步骤 2: Cython 编译 ============
echo 步骤 2: 使用 Cython 编译指定目录...
python setup_hybrid.py build_ext --build-lib build\lib

if errorlevel 1 (
    echo [31mCython compilation failed![0m
    exit /b 1
)

echo [32mCython compilation successful![0m

REM 统计编译产物
set /a pyd_count=0
for /r build\lib %%f in (*.pyd) do set /a pyd_count+=1

echo [32mGenerated !pyd_count! Cython compiled files[0m
echo.

REM ============ 步骤 3: 检查 PyArmor 并加密 drivers ============
echo 步骤 3: 检查 PyArmor 环境...

REM 检查 PyArmor 是否安装
where pyarmor >nul 2>&1
if %errorlevel% equ 0 (
    set PYARMOR_CMD=pyarmor
    goto :pyarmor_found
)

REM 尝试从 Python Scripts 目录查找
if exist "%USERPROFILE%\AppData\Local\Programs\Python\Python39\Scripts\pyarmor.exe" (
    set PYARMOR_CMD=%USERPROFILE%\AppData\Local\Programs\Python\Python39\Scripts\pyarmor.exe
    goto :pyarmor_found
)

if exist "%USERPROFILE%\AppData\Roaming\Python\Python39\Scripts\pyarmor.exe" (
    set PYARMOR_CMD=%USERPROFILE%\AppData\Roaming\Python\Python39\Scripts\pyarmor.exe
    goto :pyarmor_found
)

REM 未找到 PyArmor
echo [33mWarning: PyArmor not found, skipping encryption[0m
echo Tip: Install with 'pip install pyarmor'
set PYARMOR_CMD=
goto :skip_encryption

:pyarmor_found
echo [32mFound PyArmor[0m
echo.
echo Starting PyArmor encryption for drivers\ directory...

REM 准备加密临时目录
set ENCRYPT_TEMP=build\encrypt_temp
set ENCRYPTED_OUTPUT=build\encrypted

if exist !ENCRYPT_TEMP! rd /s /q !ENCRYPT_TEMP!
if exist !ENCRYPTED_OUTPUT! rd /s /q !ENCRYPTED_OUTPUT!
md !ENCRYPT_TEMP!
md !ENCRYPTED_OUTPUT!

REM 复制 drivers 目录到临时目录（排除 uiautomation）
if exist desktop_client\drivers (
    echo Copying drivers\ to temp directory ^(excluding uiautomation^)...
    
    REM 先复制整个 drivers 目录
    xcopy /E /I /Q desktop_client\drivers !ENCRYPT_TEMP!\drivers
    
    REM 删除 uiautomation 目录（不加密）
    if exist !ENCRYPT_TEMP!\drivers\automation_impl\uiautomation (
        rd /s /q !ENCRYPT_TEMP!\drivers\automation_impl\uiautomation
        echo [32mExcluded uiautomation\ from encryption[0m
    )
    
    echo [32mCopied drivers\ to temp directory ^(excluded uiautomation^)[0m
    
    REM 获取 PyArmor 版本
    for /f "tokens=*" %%i in ('!PYARMOR_CMD! --version') do set PYARMOR_VERSION=%%i
    
    REM 提取主版本号
    for /f "tokens=1 delims=." %%a in ("!PYARMOR_VERSION!") do (
        for /f "tokens=* delims= " %%b in ("%%a") do (
            set VERSION_NUM=%%b
            REM 移除非数字字符
            for /f "tokens=* delims=0123456789" %%c in ("!VERSION_NUM!") do set VERSION_NUM=!VERSION_NUM:%%c=!
        )
    )
    
    REM 根据版本执行加密
    if !VERSION_NUM! GEQ 8 (
        echo Using PyArmor !VERSION_NUM!.x ^(gen command^)
        !PYARMOR_CMD! gen -O !ENCRYPTED_OUTPUT!\drivers -r !ENCRYPT_TEMP!\drivers
    ) else (
        echo Using PyArmor !VERSION_NUM!.x ^(obfuscate command^)
        !PYARMOR_CMD! obfuscate --output !ENCRYPTED_OUTPUT!\drivers --recursive !ENCRYPT_TEMP!\drivers
    )
    
    if errorlevel 1 (
        echo [31mPyArmor encryption failed[0m
        exit /b 1
    )
    
    echo [32mDrivers\ encryption successful[0m
    
    REM 将加密后的文件复制到 build\lib
    if exist build\lib\desktop_client\drivers rd /s /q build\lib\desktop_client\drivers
    if not exist build\lib\desktop_client md build\lib\desktop_client
    xcopy /E /I /Q !ENCRYPTED_OUTPUT!\drivers build\lib\desktop_client\drivers
    echo [32mCopied encrypted drivers\ to build directory[0m
    
    REM 单独复制未加密的 uiautomation 目录
    if exist desktop_client\drivers\automation_impl\uiautomation (
        if not exist build\lib\desktop_client\drivers\automation_impl md build\lib\desktop_client\drivers\automation_impl
        xcopy /E /I /Q desktop_client\drivers\automation_impl\uiautomation build\lib\desktop_client\drivers\automation_impl\uiautomation
        echo [32mCopied uiautomation\ directory ^(unencrypted^)[0m
    )
) else (
    echo [33mWarning: desktop_client\drivers directory not found[0m
)

:skip_encryption
echo.

REM ============ 步骤 4: 处理未编译的文件 ============
echo 步骤 4: 处理其他文件...

REM 删除已编译目录中的 .py 文件（保留 __init__.py）
set COMPILED_DIRS=models runtime utils execute ext_modules clients communications
for %%d in (%COMPILED_DIRS%) do (
    if exist build\lib\desktop_client\%%d (
        for /r build\lib\desktop_client\%%d %%f in (*.py) do (
            set "file=%%~nxf"
            if not "!file!"=="__init__.py" (
                del "%%f" 2>nul
            )
        )
        echo [32mDeleted .py files in %%d\ ^(kept __init__.py^)[0m
    )
)

echo.
echo Copying other directories to build directory...

REM 复制其他未处理的目录
for /d %%d in (desktop_client\*) do (
    set "dir_name=%%~nxd"
    
    REM 跳过已处理的目录
    if not "!dir_name!"=="models" (
        if not "!dir_name!"=="runtime" (
            if not "!dir_name!"=="utils" (
                if not "!dir_name!"=="execute" (
                    if not "!dir_name!"=="ext_modules" (
                        if not "!dir_name!"=="clients" (
                            if not "!dir_name!"=="communications" (
                                if not "!dir_name!"=="drivers" (
                                    if not "!dir_name!"=="__pycache__" (
                                        if not exist build\lib\desktop_client\!dir_name! (
                                            xcopy /E /I /Q "%%d" build\lib\desktop_client\!dir_name!
                                            echo [32mCopied directory: !dir_name![0m
                                        )
                                    )
                                )
                            )
                        )
                    )
                )
            )
        )
    )
)

echo [32mFile processing completed[0m
echo.

REM ============ 步骤 5: 清理中间文件 ============
echo 步骤 5: 清理中间文件...

REM 清理 Cython 生成的 .c/.cpp 文件
for /r build\lib %%f in (*.c) do del "%%f" 2>nul
for /r build\lib %%f in (*.cpp) do del "%%f" 2>nul

REM 清理临时目录
if exist build\cython_temp rd /s /q build\cython_temp
if exist build\encrypt_temp rd /s /q build\encrypt_temp
if exist build\encrypted rd /s /q build\encrypted

echo [32mIntermediate files cleaned[0m
echo.

REM ============ 步骤 6: 构建 wheel 包 ============
echo 步骤 6: 构建 wheel 包...
echo.

REM 使用独立的 Python 脚本生成 setup_package.py
echo 生成 setup_package.py...
python create_setup_package.py

if errorlevel 1 (
    echo [31m生成 setup_package.py 失败！[0m
    exit /b 1
)

echo.
echo Switching to build directory for packaging...
cd build
python setup_package.py bdist_wheel --dist-dir ..\dist > ..\packaging.log 2>&1
set PACKAGE_RESULT=%errorlevel%
type ..\packaging.log
cd ..

if %PACKAGE_RESULT% neq 0 (
    echo [31mWheel packaging failed![0m
    echo See packaging.log for details
    exit /b 1
)

REM 检查打包日志中是否有 adding .pyd 的输出
echo.
echo Checking packaging log...

findstr /C:"adding" packaging.log | findstr /C:".pyd" > nul
if %errorlevel% equ 0 (
    echo [32mFound 'adding .pyd' records in packaging log[0m
    echo Examples:
    findstr /C:"adding" packaging.log | findstr /C:".pyd" | more +0 | findstr /N "^" | findstr "^[1-5]:"
) else (
    echo [33mWarning: No 'adding .pyd' records found in packaging log[0m
    echo This may indicate binary files were not included in the wheel
    echo.
    echo Please check:
    echo   1. Does build\lib have .pyd files?
    echo   2. Run diagnose-build.sh or check build\lib manually
)

REM 清理临时文件
del build\setup_package.py 2>nul

echo.
echo [32mWheel package built successfully![0m
echo.

REM ============ 步骤 7: 复制到上级 dist 目录 ============
if exist ..\..\..\dist (
    echo 步骤 7: 复制到上级 dist 目录...
    xcopy /Y .\dist\*.whl ..\..\..\dist\
    echo [32mCopied to ..\..\..\dist\[0m
    echo.
)

REM ============ 验证构建结果 ============
echo.
echo ==========================================
echo 验证构建结果
echo ==========================================

REM 检查源代码目录是否干净
set /a pyd_in_source=0
for /r desktop_client %%f in (*.pyd) do set /a pyd_in_source+=1

if !pyd_in_source! equ 0 (
    echo [32mSource directory clean ^(no .pyd files^)[0m
) else (
    echo [33mFound !pyd_in_source! .pyd files in source directory[0m
)

REM 验证编译结果
echo.
echo Compilation results:
echo   - Cython compiled .pyd files: !pyd_count!

if defined PYARMOR_CMD (
    set /a encrypted_count=0
    for /r build\lib\desktop_client\drivers %%f in (*.py) do set /a encrypted_count+=1
    echo   - PyArmor encrypted files: !encrypted_count!
)

REM 显示构建产物
echo.
echo Build artifacts:
echo   - Compiled files: build\lib\desktop_client\
echo   - Wheel package: dist\
dir /b dist\*.whl 2>nul

REM 关键验证：检查 wheel 包中的文件数量
echo.
echo ==========================================
echo 验证 Wheel 包内容
echo ==========================================

for /f "delims=" %%f in ('dir /b /od dist\*.whl 2^>nul') do set WHEEL_FILE=dist\%%f

if exist "!WHEEL_FILE!" (
    echo 检查文件: !WHEEL_FILE!
    echo.
    
    REM 创建临时目录解压检查
    if exist temp_whl_check rd /s /q temp_whl_check
    mkdir temp_whl_check
    
    REM 解压 wheel 包
    python -m zipfile -e "!WHEEL_FILE!" temp_whl_check > nul 2>&1
    
    REM 统计文件
    set /a whl_pyd_count=0
    set /a whl_dll_count=0
    set /a whl_py_count=0
    
    for /r temp_whl_check %%f in (*.pyd) do set /a whl_pyd_count+=1
    for /r temp_whl_check %%f in (*.dll) do set /a whl_dll_count+=1
    for /r temp_whl_check %%f in (*.py) do set /a whl_py_count+=1
    
    set /a whl_total=!whl_pyd_count!+!whl_dll_count!
    
    echo Wheel 包中的文件:
    echo   - .pyd 文件: !whl_pyd_count!
    echo   - .dll 文件: !whl_dll_count!
    echo   - .py 文件: !whl_py_count!
    echo   - 二进制文件总数: !whl_total!
    
    if !whl_total! equ 0 (
        echo.
        echo [31m错误：Wheel 包中没有二进制文件！[0m
        echo.
        echo 问题诊断：
        echo   1. 检查 packaging.log 中的错误信息
        echo   2. 检查 build\lib 目录是否有 .pyd 文件
        echo.
        echo 可能的原因：
        echo   - package_data 配置未生效
        echo   - setuptools 版本问题（尝试: pip install --upgrade setuptools^)
        
        rd /s /q temp_whl_check
        exit /b 1
    ) else if !whl_total! lss 50 (
        echo.
        echo [33m警告：Wheel 包中的二进制文件数量偏少（!whl_total!）[0m
        echo 预期应该有 100+ 个文件
    ) else (
        echo.
        echo [32m✅ Wheel 包内容看起来正常！[0m
    )
    
    REM 显示几个示例文件
    if !whl_pyd_count! gtr 0 (
        echo.
        echo 示例 .pyd 文件（wheel 包中）:
        dir /b /s temp_whl_check\*.pyd 2>nul | findstr "desktop_client" | more +0 | findstr /N "^" | findstr "^[1-5]:" | findstr /V "^[0-9]*:" > nul
        for /f "delims=" %%f in ('dir /b /s temp_whl_check\*.pyd 2^>nul ^| findstr "desktop_client"') do (
            set "pyd_file=%%f"
            set "pyd_file=!pyd_file:*desktop_client=desktop_client!"
            echo   !pyd_file!
            set /a pyd_shown+=1
            if !pyd_shown! geq 5 goto :end_pyd_list
        )
        :end_pyd_list
    )
    
    REM 清理临时目录
    rd /s /q temp_whl_check
)

echo.
echo ==========================================
echo [32mHybrid compilation completed![0m
echo ==========================================
echo.
echo Directory status:
echo   - desktop_client\                        ^<- Source code ^(clean^) [32m[OK][0m
echo   - build\lib\desktop_client\models\       ^<- Cython compiled [32m[OK][0m
echo   - build\lib\desktop_client\runtime\      ^<- Cython compiled [32m[OK][0m
echo   - build\lib\desktop_client\utils\        ^<- Cython compiled [32m[OK][0m
echo   - build\lib\desktop_client\execute\      ^<- Cython compiled [32m[OK][0m
echo   - build\lib\desktop_client\ext_modules\  ^<- Cython compiled [32m[OK][0m
echo   - build\lib\desktop_client\clients\      ^<- Cython compiled [32m[OK][0m
echo   - build\lib\desktop_client\communications\ ^<- Cython compiled [32m[OK][0m
echo   - build\lib\desktop_client\drivers\      ^<- PyArmor encrypted [32m[OK][0m
echo     └── automation_impl\uiautomation\      ^<- Unencrypted [33m[WARNING][0m
echo   - dist\                                  ^<- wheel package [32m[OK][0m
echo.

endlocal

