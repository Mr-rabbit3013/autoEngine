@echo off
REM Cython 编译脚本 (Windows)
REM 用于将 engine_bridge 目录下的所有 Python 文件编译为 .pyd 文件

echo ==========================================
echo 开始 Cython 编译 Engine Bridge
echo ==========================================

REM 清理旧的编译文件
echo 清理旧的编译文件...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist *.egg-info rmdir /s /q *.egg-info
for /r engine_bridge %%f in (*.pyd) do del "%%f"
for /r engine_bridge %%f in (*.c) do del "%%f"
for /r engine_bridge %%f in (*.cpp) do del "%%f"

REM 编译扩展模块
echo 使用 Cython 编译 Python 文件...
python setupcython.py build_ext --inplace

if %ERRORLEVEL% EQU 0 (
    echo [成功] 编译成功！
    
    REM 删除原始 .py 文件（保留 __init__.py）
    echo 删除已编译的原始 .py 文件（保留 __init__.py）...
    for /r engine_bridge %%f in (*.py) do (
        if not "%%~nxf"=="__init__.py" (
            del "%%f"
        )
    )
    
    REM 删除 .c 文件
    for /r engine_bridge %%f in (*.c) do del "%%f"
    for /r engine_bridge %%f in (*.cpp) do del "%%f"
    
    echo [成功] 清理完成
) else (
    echo [错误] 编译失败！
    exit /b 1
)

REM 构建 wheel 包
echo 构建 wheel 包...
python setupcython.py bdist_wheel

if %ERRORLEVEL% EQU 0 (
    echo ==========================================
    echo [成功] 构建完成！
    echo ==========================================
    echo Wheel 包位置: dist\
    dir dist\*.whl
    
    REM 复制到上级 dist 目录
    if exist ..\dist\ (
        copy dist\*.whl ..\dist\
        echo [成功] 已复制到 ..\dist\
    )
) else (
    echo [错误] 构建失败！
    exit /b 1
)

echo ==========================================
echo [成功] 全部完成！
echo ==========================================

pause

