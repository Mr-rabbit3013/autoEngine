# Engine Bridge Cython 编译说明

## 概述

本配置使用 Cython 将 `engine_bridge` 目录下的所有 Python 源代码编译为二进制扩展模块（.so 或 .pyd 文件），以保护源代码不被客户直接访问。

## 与其他编译方式的区别

本项目提供了多种代码保护方案：

| 文件 | 方式 | 说明 |
|------|------|------|
| `setup.py` | 普通打包 | 不加密，源码可见 |
| `setup2.py` | Pyarmor 加密 | 使用 Pyarmor 进行代码混淆加密 |
| `setupcython.py` | Cython 编译 | **本方案**：编译为二进制 .so/.pyd 文件 |

**使用 Cython 的优势：**
- ✅ 编译为 C 扩展，性能更好
- ✅ 完全二进制化，源码无法查看
- ✅ 不依赖 Pyarmor 许可证
- ⚠️ 需要为不同平台分别编译

## 前置要求

确保已安装以下依赖：

```bash
pip install setuptools wheel Cython
```

### 编译器要求

**Windows:**
- Visual Studio 2019 或更高版本
- 或者 Microsoft C++ Build Tools

**Linux:**
```bash
sudo apt-get install build-essential python3-dev
```

**macOS:**
```bash
xcode-select --install
```

## 编译步骤

### 方式 1: 完整编译（删除源码）- 推荐用于生产环境

```bash
cd /Users/lingzhi/Workplace/AI_Workplace/CloudEngine/engineBridge
chmod +x build-cython.sh
./build-cython.sh
```

这个脚本会：
1. 清理旧的编译文件
2. 使用 Cython 编译所有 Python 文件（约 64 个文件）
3. **删除原始 .py 文件**（保留 `__init__.py`）
4. 构建 wheel 包
5. 自动复制到 `../dist/` 目录

### 方式 2: 编译但保留源码（用于开发调试）

```bash
chmod +x build-cython-keep-py.sh
./build-cython-keep-py.sh
```

### Windows 系统

```cmd
build-cython.bat
```

### 手动编译

如果需要更多控制：

```bash
# 1. 清理旧文件
rm -rf build dist *.egg-info

# 2. 编译扩展模块
python3 setupcython.py build_ext --inplace

# 3. 删除原始 .py 文件（可选）
find engine_bridge -name "*.py" ! -name "__init__.py" -type f -delete

# 4. 构建 wheel 包
python3 setupcython.py bdist_wheel

# 5. 安装到本地（可选）
pip install dist/enginebridge-0.0.33-*.whl
```

## 验证编译

使用验证脚本检查编译是否成功：

```bash
python3 verify-cython-build.py
```

输出示例：
```
============================================================
Engine Bridge Cython 编译验证
============================================================

文件统计:
  .py  文件: 4
  .so  文件: 60
  .pyd 文件: 0
  .c   文件: 0 (应该为 0)

✅ 检测到 60 个编译后的文件

尝试导入模块...
✅ 成功导入 engine_bridge
✅ 成功导入 cloud_bridge
✅ 成功导入 engine_android_bridge
✅ 成功导入 engine_automator_bridge
✅ 成功导入 engine_webdriver_bridge

============================================================
✅ 验证完成!
============================================================
```

## 编译后的目录结构

编译成功后，`engine_bridge` 目录结构示例：

```
engine_bridge/
├── __init__.py  (保留)
├── cloud_bridge/
│   ├── __init__.py  (保留)
│   ├── data_cast.cpython-39-darwin.so  (编译后)
│   ├── engine_context.cpython-39-darwin.so  (编译后)
│   └── engine_api/
│       ├── __init__.py
│       ├── by.cpython-39-darwin.so
│       └── ...
├── engine_android_bridge/
│   ├── __init__.py
│   ├── utils.cpython-39-darwin.so
│   └── ...
└── ...
```

## 分发

编译完成后，在 `dist/` 目录下会生成平台相关的 wheel 包：

```bash
# macOS
enginebridge-0.0.33-cp39-cp39-macosx_11_0_arm64.whl

# Linux
enginebridge-0.0.33-cp39-cp39-linux_x86_64.whl

# Windows
enginebridge-0.0.33-cp39-cp39-win_amd64.whl
```

客户安装：
```bash
pip install enginebridge-0.0.33-*.whl
```

## 重要注意事项

### 1. 平台相关性 ⚠️

编译后的文件是**平台和 Python 版本强相关**的：

| 平台 | 需要 | 文件扩展名 |
|------|------|-----------|
| Linux x86_64 | 在 Linux 上编译 | `.so` |
| macOS (Intel) | 在 macOS Intel 上编译 | `.so` |
| macOS (Apple Silicon) | 在 macOS ARM64 上编译 | `.so` |
| Windows | 在 Windows 上编译 | `.pyd` |

**建议在 CI/CD 中为每个平台单独编译。**

### 2. Python 版本绑定 ⚠️

- Python 3.9 编译的 → 只能在 Python 3.9 使用
- Python 3.10 编译的 → 只能在 Python 3.10 使用

### 3. 源码备份 ⚠️

**在执行 `build-cython.sh` 前，请确保：**
- git 仓库是干净的（已提交所有更改）
- 或者有源码的备份

因为该脚本会删除原始 `.py` 文件！

### 4. 恢复源码

如果需要恢复原始源码：

```bash
# 从 git 恢复
git checkout engine_bridge

# 或者从备份恢复
cp -r engine_bridge.backup engine_bridge
```

## 性能对比

Cython 编译后的代码通常会有性能提升：

| 场景 | 原始 Python | Cython 编译 | 提升 |
|------|------------|------------|------|
| 计算密集型 | 基准 | 快 2-10 倍 | ⬆️⬆️ |
| I/O 密集型 | 基准 | 快 10-30% | ⬆️ |
| 纯调用开销 | 基准 | 慢 5-10% | ⬇️ |

## 与 Pyarmor 对比

| 特性 | Cython | Pyarmor |
|------|--------|---------|
| 保护强度 | 高（二进制） | 高（加密混淆） |
| 性能 | 通常更快 | 略慢 |
| 平台相关性 | 是 | 否 |
| 依赖许可证 | 否 | 是（商业使用） |
| 编译复杂度 | 中等 | 简单 |
| 调试难度 | 困难 | 困难 |

## 常见问题

### Q: 编译失败，提示找不到编译器

**A**: 确保已安装 C/C++ 编译器：
- Windows: 安装 Visual Studio Build Tools
- Linux: `sudo apt-get install build-essential python3-dev`
- macOS: `xcode-select --install`

### Q: 导入编译后的模块时出错

**A**: 检查：
1. Python 版本是否匹配（编译和运行环境）
2. 平台是否匹配（不能在 Linux 上使用 Windows 编译的）
3. 是否有依赖的 .so 文件缺失

### Q: 可以同时使用 Cython 和 Pyarmor 吗？

**A**: 不建议。两者都是代码保护方案，选择其一即可：
- 追求性能 + 完全二进制化 → Cython
- 追求简单 + 跨平台 → Pyarmor

### Q: 编译后的文件体积变大了

**A**: 这是正常的。Cython 编译后会包含 C 扩展的元数据和调试信息。可以通过 strip 命令减小体积：
```bash
find engine_bridge -name "*.so" -exec strip {} \;
```

## 开发工作流建议

1. **开发阶段**: 使用原始 `.py` 文件或 `build-cython-keep-py.sh`
2. **测试阶段**: 使用 `build-cython-keep-py.sh` 编译后测试
3. **发布阶段**: 使用 `build-cython.sh` 完整编译并删除源码
4. **版本控制**: `.gitignore` 中排除 `*.so`、`*.pyd`、`build/`、`dist/`

## 联系方式

如有问题，请联系：
- 作者: qiutian
- 网站: https://rpa.qiutian.cn

