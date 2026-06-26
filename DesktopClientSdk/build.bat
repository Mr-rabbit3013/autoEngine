@echo off
setlocal enabledelayedexpansion

REM Cython 编译脚本 - Windows 版本

echo ==========================================
echo 开始 Cython 编译 Desktop Client SDK
echo ==========================================

REM ============ 步骤 1: 清理旧的构建文件 ============
echo.
echo 步骤 1: 清理旧的构建文件...
if exist build rd /s /q build
if exist dist rd /s /q dist
for %%f in (*.egg-info) do (
    if exist "%%f" rd /s /q "%%f"
)

REM ============ 步骤 2: 备份原始代码 ============
echo.
echo 步骤 2: 备份原始代码...
if exist desktop_client_backup rd /s /q desktop_client_backup
xcopy /E /I /Y desktop_client desktop_client_backup >nul
echo   ✓ 已备份原始代码

REM ============ 步骤 3: 移除 uiautomation ============
echo.
echo 步骤 3: 移除 uiautomation（已独立打包）...
if exist "desktop_client\drivers\automation_impl\uiautomation" (
    rd /s /q "desktop_client\drivers\automation_impl\uiautomation"
    echo   ✓ 已删除 uiautomation
)

REM ============ 步骤 4: 使用 Cython 编译 ============
echo.
echo 步骤 4: 使用 Cython 编译...
python setup.py build_ext --inplace > build_compile.log 2>&1
if errorlevel 1 (
    echo ❌ 编译失败！
    echo 查看完整日志: build_compile.log
    rd /s /q desktop_client
    move desktop_client_backup desktop_client >nul
    exit /b 1
)

REM 显示编译日志的关键信息
findstr /C:"cythonizing" /C:"compiling" build_compile.log | more

echo ✓ 编译成功！

REM 统计编译产物
set /a so_count=0
set /a pyd_count=0
for /r desktop_client %%f in (*.so) do set /a so_count+=1
for /r desktop_client %%f in (*.pyd) do set /a pyd_count+=1
set /a total=!so_count!+!pyd_count!
echo ✓ 生成了 !total! 个编译文件 (!so_count! .so, !pyd_count! .pyd)

REM ============ 步骤 5: 删除所有 Python 源码 ============
echo.
echo 步骤 5: 删除所有 Python 源码（包括 __init__.py 和 __main__.py）...
for /r desktop_client %%f in (*.py) do (
    del /f /q "%%f" 2>nul
)

REM 统计剩余文件
set /a py_remaining=0
set /a so_count=0
for /r desktop_client %%f in (*.py) do set /a py_remaining+=1
for /r desktop_client %%f in (*.so *.pyd) do set /a so_count+=1
echo   ✓ 剩余 .py 文件: !py_remaining! 个（应该为 0）
echo   ✓ 编译的 .so/.pyd 文件: !so_count! 个

if !py_remaining! gtr 0 (
    echo   ⚠️  警告：仍有 !py_remaining! 个 .py 文件未删除
)

REM ============ 步骤 5.5: 为有 .so 文件的目录创建空的 __init__.py ============
echo.
echo 步骤 5.5: 为有 .so/.pyd 文件的目录创建空的 __init__.py（用于包结构）...
set /a init_count=0

REM 使用 PowerShell 来创建空的 __init__.py
powershell -Command "Get-ChildItem -Path desktop_client -Recurse -Directory | ForEach-Object { $dir = $_.FullName; $hasSo = Get-ChildItem -Path $dir -Filter '*.so' -ErrorAction SilentlyContinue; $hasPyd = Get-ChildItem -Path $dir -Filter '*.pyd' -ErrorAction SilentlyContinue; if ($hasSo -or $hasPyd) { $initFile = Join-Path $dir '__init__.py'; if (-not (Test-Path $initFile)) { New-Item -Path $initFile -ItemType File -Force | Out-Null; Write-Host \"  ✓ 创建: $initFile\" } } }"

REM 统计创建的 __init__.py
for /r desktop_client %%f in (__init__.py) do set /a init_count+=1
echo   ✓ 创建了 !init_count! 个空的 __init__.py 文件（用于包结构）

REM ============ 步骤 6: 清理中间文件 ============
echo.
echo 步骤 6: 清理中间文件...
for /r desktop_client %%f in (*.c *.cpp) do (
    del /f /q "%%f" 2>nul
)
echo ✓ 中间文件已清理

REM ============ 步骤 7: 准备打包 ============
echo.
echo 步骤 7: 准备打包...
REM 临时移动 backup 到外部，避免被打包
if exist ..\desktop_client_backup_temp rd /s /q ..\desktop_client_backup_temp
move desktop_client_backup ..\desktop_client_backup_temp >nul

REM ============ 步骤 7.5: 验证打包前状态 ============
echo.
echo 步骤 7.5: 验证打包前状态（确保只有空的 __init__.py，没有其他 .py 源码）...
REM 再次确认删除所有非 __init__.py 的 .py 文件
for /r desktop_client %%f in (*.py) do (
    if /i not "%%~nxf"=="__init__.py" (
        del /f /q "%%f" 2>nul
    )
)

REM 确保所有 __init__.py 都是空的（使用 PowerShell）
powershell -Command "Get-ChildItem -Path desktop_client -Recurse -Filter '__init__.py' -File | ForEach-Object { if ($_.Length -gt 0) { Set-Content -Path $_.FullName -Value '' -NoNewline } }"

REM 验证文件数量
set /a non_init_py=0
set /a init_count=0
set /a py_count=0
set /a so_count=0

for /r desktop_client %%f in (*.py) do (
    if /i not "%%~nxf"=="__init__.py" (
        set /a non_init_py+=1
    ) else (
        set /a init_count+=1
    )
    set /a py_count+=1
)

for /r desktop_client %%f in (*.so *.pyd) do set /a so_count+=1

echo   ✓ 剩余 .py 文件: !py_count! 个（应该等于 __init__.py 数量: !init_count!）
echo   ✓ __init__.py 文件: !init_count! 个（空的，用于包结构）
echo   ✓ 编译的 .so/.pyd 文件: !so_count! 个

if !non_init_py! gtr 0 (
    echo   ⚠️  警告：发现 !non_init_py! 个非 __init__.py 的 .py 文件，正在强制删除...
    for /r desktop_client %%f in (*.py) do (
        if /i not "%%~nxf"=="__init__.py" (
            del /f /q "%%f" 2>nul
        )
    )
)

REM 验证所有 __init__.py 都是空的
powershell -Command "$nonEmpty = 0; Get-ChildItem -Path desktop_client -Recurse -Filter '__init__.py' -File | ForEach-Object { if ($_.Length -gt 0) { $nonEmpty++ } }; if ($nonEmpty -eq 0) { Write-Host '  ✅ 所有 __init__.py 文件都是空的（无源码，仅用于包结构）' } else { Write-Host \"  ⚠️  警告：发现 $nonEmpty 个非空的 __init__.py 文件，正在清空...\"; Get-ChildItem -Path desktop_client -Recurse -Filter '__init__.py' -File | ForEach-Object { if ($_.Length -gt 0) { Set-Content -Path $_.FullName -Value '' -NoNewline } } }"

REM ============ 步骤 7.6: 构建 wheel 包 ============
echo.
echo 步骤 7.6: 构建 wheel 包（包含 .so 二进制文件和空的 __init__.py）...
REM 打包（包含 .so 文件和空的 __init__.py，空的 __init__.py 用于标识包结构）
REM 自定义的 bdist_wheel 命令会自动从 wheel 包中移除非空的 .py 文件，保留空的 __init__.py
python setup.py bdist_wheel > build_package.log 2>&1

set PACK_EXIT=%ERRORLEVEL%

REM 显示打包日志的最后几行
echo.
echo 打包日志（最后 20 行）:
powershell -Command "Get-Content build_package.log -Tail 20"

REM ============ 步骤 8: 恢复原始代码 ============
echo.
echo 步骤 8: 恢复原始代码...
rd /s /q desktop_client
move ..\desktop_client_backup_temp desktop_client >nul
echo   ✓ 源码目录已恢复

if !PACK_EXIT! neq 0 (
    echo.
    echo ❌ 打包失败！
    echo 查看完整日志: build_package.log
    exit /b 1
)

echo.
echo ✓ Wheel 包构建成功！

REM ============ 步骤 9: 复制到上级 dist 目录 ============
if exist "..\..\..\dist" (
    echo.
    echo 步骤 9: 复制到上级 dist 目录...
    xcopy /y dist\*.whl ..\..\..\dist\ >nul
    echo ✓ 已复制到 ..\..\..\dist\
)

REM ============ 步骤 10: 验证构建结果 ============
echo.
echo ==========================================
echo 步骤 10: 验证构建结果
echo ==========================================

REM 检查源代码目录是否保持干净
set /a so_in_source=0
for /r desktop_client %%f in (*.so *.pyd) do set /a so_in_source+=1
if !so_in_source! equ 0 (
    echo ✅ 源代码目录干净（无 .so 文件）
) else (
    echo ⚠️  源代码目录中发现 !so_in_source! 个 .so 文件
)

REM 检查 wheel 包内容
for %%f in (dist\*robot-*.whl) do (
    set WHEEL_FILE=%%f
    goto :check_wheel
)
:check_wheel

if exist "!WHEEL_FILE!" (
    echo.
    echo Wheel 包内容检查:
    
    REM 检查二进制文件
    powershell -Command "$zip = [System.IO.Compression.ZipFile]::OpenRead('!WHEEL_FILE!'); $soCount = ($zip.Entries | Where-Object { $_.Name -match '\.(so|pyd)$' }).Count; $zip.Dispose(); Write-Host \"  二进制文件 (.so/.pyd): $soCount 个\""
    
    REM 检查 Python 源码
    powershell -Command "$zip = [System.IO.Compression.ZipFile]::OpenRead('!WHEEL_FILE!'); $pyCount = ($zip.Entries | Where-Object { $_.Name -match '\.py$' }).Count; $initCount = ($zip.Entries | Where-Object { $_.Name -match '__init__\.py$' }).Count; $mainCount = ($zip.Entries | Where-Object { $_.Name -match '__main__\.py$' }).Count; $zip.Dispose(); Write-Host \"  .py 文件总数: $pyCount 个\"; Write-Host \"  __init__.py: $initCount 个（应该是空的）\"; Write-Host \"  __main__.py: $mainCount 个（应该为 0）\""
    
    REM 检查 __init__.py 是否都是空的
    powershell -Command "$zip = [System.IO.Compression.ZipFile]::OpenRead('!WHEEL_FILE!'); $initFiles = $zip.Entries | Where-Object { $_.Name -match '__init__\.py$' }; $nonEmpty = 0; foreach ($entry in $initFiles) { $stream = $entry.Open(); $bytes = New-Object byte[] $entry.Length; $stream.Read($bytes, 0, $entry.Length) | Out-Null; $stream.Close(); if ($bytes.Length -gt 0 -and ($bytes | Where-Object { $_ -ne 0 }).Count -gt 0) { $nonEmpty++ } }; $zip.Dispose(); if ($nonEmpty -eq 0) { Write-Host '  ✅ 所有 __init__.py 都是空的（无源码），没有 __main__.py' } else { Write-Host \"  ⚠️  警告：发现 $nonEmpty 个非空的 __init__.py 文件\" }"
)

REM 显示构建产物
echo.
echo 构建产物：
echo   - Wheel 包: dist\
dir /b dist\*.whl 2>nul

echo.
echo ==========================================
echo ✅ 构建完成！
echo ==========================================
echo.
echo 目录状态：
echo   - desktop_client\      ← 源代码（已恢复）✅
echo   - dist\               ← wheel 包（只含 .so）✅
echo.

endlocal
