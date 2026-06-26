# Engine Bridge 构建方式对比

## 三种构建方式快速对比

| 特性 | 普通打包<br>`setup.py` | Pyarmor 加密<br>`setup2.py` | **Cython 编译**<br>`setupcython.py` |
|------|-------------------|----------------------|--------------------------|
| **保护等级** | ❌ 无保护 | ✅ 高（加密混淆） | ✅ 高（二进制化） |
| **源码可读性** | ✅ 完全可读 | ❌ 不可读 | ❌ 不可读 |
| **性能** | 基准 | 略慢 5-10% | 快 10-200% |
| **跨平台** | ✅ 是 | ✅ 是 | ❌ 需分别编译 |
| **依赖许可证** | ❌ 无 | ⚠️ 是（商业） | ❌ 无 |
| **文件体积** | 小 | 中等 | 大 |
| **编译速度** | 快 | 快 | 慢 |
| **调试难度** | 简单 | 困难 | 困难 |
| **Python 版本** | 兼容性好 | 兼容性好 | 强绑定 |

## 快速命令对比

### 1. 普通打包（无保护）

```bash
# 使用 setup.py
./build.sh
```

**适用场景：**
- ✅ 开发测试
- ✅ 内部使用
- ❌ 不推荐给客户

**输出：** `dist/enginebridge-0.0.33-py3-none-any.whl`

---

### 2. Pyarmor 加密打包

```bash
# 使用 setup2.py
./build-encrypt.sh
```

**适用场景：**
- ✅ 需要跨平台分发
- ✅ 不需要极致性能
- ⚠️ 商业使用需要 Pyarmor 许可证

**输出：** `encryptDist/enginebridge-0.0.33-py3-none-any.whl`

---

### 3. Cython 编译（推荐）⭐

```bash
# 使用 setupcython.py
./build-cython.sh           # 删除源码
# 或
./build-cython-keep-py.sh   # 保留源码（调试用）
```

**适用场景：**
- ✅ 追求最高性能
- ✅ 需要最强保护
- ✅ 可以为不同平台分别编译
- ❌ 不适合需要单个包跨平台的场景

**输出：** `dist/enginebridge-0.0.33-cp39-cp39-macosx_11_0_arm64.whl`

---

## 详细使用指南

### 方式 1：普通打包

```bash
cd engineBridge
./build.sh
```

**特点：**
- 最快速、最简单
- 源码完全暴露
- 仅用于开发测试

---

### 方式 2：Pyarmor 加密

**前提条件：**
```bash
pip install pyarmor
```

**执行编译：**
```bash
cd engineBridge
./build-encrypt.sh
```

**优点：**
- 跨平台，一次编译到处运行
- 加密强度高
- 编译速度快

**缺点：**
- 商业使用需要购买许可证
- 性能略有下降
- 依赖 Pyarmor runtime

**输出说明：**
- 加密后的代码在 `encryptDist/` 目录
- Wheel 包在 `dist/` 目录

---

### 方式 3：Cython 编译（推荐）⭐

**前提条件：**
```bash
# 安装依赖
pip install -r requirements-build.txt

# 安装编译器
# macOS
xcode-select --install

# Linux
sudo apt-get install build-essential python3-dev

# Windows
# 下载安装 Visual Studio Build Tools
```

**执行编译：**

**生产环境（完全删除源码）：**
```bash
cd engineBridge
./build-cython.sh
```

**开发环境（保留源码）：**
```bash
./build-cython-keep-py.sh
```

**Windows：**
```cmd
build-cython.bat
```

**验证编译结果：**
```bash
python3 verify-cython-build.py
```

**优点：**
- ✅ 编译为 C 扩展，性能最佳
- ✅ 完全二进制化，无法反编译
- ✅ 不依赖任何加密工具
- ✅ 性能提升显著（特别是计算密集型）

**缺点：**
- ⚠️ 需要为不同平台分别编译
- ⚠️ 编译时间较长
- ⚠️ 与 Python 版本强绑定

**多平台编译策略：**

如果需要支持多个平台，可以使用 CI/CD：

```yaml
# GitHub Actions 示例
jobs:
  build:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest, macos-latest]
        python-version: [3.8, 3.9, 3.10, 3.11]
    runs-on: ${{ matrix.os }}
    steps:
      - name: Build wheel
        run: ./build-cython.sh  # 或 build-cython.bat
```

---

## 推荐选择

### 场景 1：内部开发测试
```bash
./build.sh  # 普通打包
```

### 场景 2：外部分发（跨平台）
```bash
./build-encrypt.sh  # Pyarmor 加密
```

### 场景 3：外部分发（追求性能和安全）⭐ 推荐
```bash
./build-cython.sh  # Cython 编译
```

### 场景 4：混合策略
```bash
# 主要平台：Cython 编译（性能最佳）
./build-cython.sh

# 小众平台：Pyarmor 加密（兼容性好）
./build-encrypt.sh
```

---

## 编译输出对比

### 普通打包输出
```
dist/
└── enginebridge-0.0.33-py3-none-any.whl  (通用包)
```

### Pyarmor 加密输出
```
encryptDist/
└── engine_bridge/  (加密后的代码)
    ├── __init__.py
    ├── pyarmor_runtime_000000/  (runtime)
    └── ...

dist/
└── enginebridge-0.0.33-py3-none-any.whl  (通用包)
```

### Cython 编译输出
```
engine_bridge/
├── __init__.py
├── cloud_bridge/
│   ├── __init__.py
│   ├── data_cast.cpython-39-darwin.so  ⬅️ 二进制文件
│   └── ...
└── ...

dist/
└── enginebridge-0.0.33-cp39-cp39-macosx_11_0_arm64.whl  ⬅️ 平台相关
```

---

## 常见问题

### Q1: 我应该选择哪种方式？

**回答：**
- **开发阶段**：普通打包 (`./build.sh`)
- **客户分发 + 跨平台**：Pyarmor (`./build-encrypt.sh`)
- **客户分发 + 性能优先**：Cython (`./build-cython.sh`) ⭐ 推荐

### Q2: Cython 编译后真的无法反编译吗？

**回答：** 
是的。Cython 编译后是 C 扩展的二进制文件（.so 或 .pyd），与直接用 C 写的扩展一样，只能看到函数名等符号信息，无法还原源码逻辑。

### Q3: 为什么不同时使用 Pyarmor + Cython？

**回答：**
没必要，两者都提供了足够的保护。同时使用反而会：
- 降低性能
- 增加体积
- 复杂化构建流程

### Q4: Cython 编译会提升多少性能？

**回答：**
取决于代码类型：
- 纯 Python 逻辑：提升 10-30%
- 循环计算：提升 50-200%
- I/O 操作：提升 5-15%
- 简单函数调用：可能略慢

### Q5: 能否在 macOS 上编译 Windows 版本？

**回答：**
不能。需要在目标平台上编译：
- Windows 版本 → 在 Windows 上编译
- Linux 版本 → 在 Linux 上编译
- macOS 版本 → 在 macOS 上编译

建议使用 CI/CD（如 GitHub Actions）自动化多平台编译。

---

## 更多信息

- 普通打包：查看 `setup.py`
- Pyarmor 加密：查看 `setup2.py` 和 `build-encrypt.sh`
- **Cython 编译：查看 `README_CYTHON_BUILD.md`** ⭐ 推荐阅读

---

## 联系方式

如有问题，请联系：
- 作者: qiutian  
- 网站: https://rpa.qiutian.cn

