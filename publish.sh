#!/usr/bin/env bash
set -e

# 统一发布打包脚本
# 1. 调用 build_all.sh 生成所有 whl 到根目录 dist/
# 2. 将 dist/ + tests/ 打成一个发布 zip
# 3. 自动生成启动说明 README_PUBLISH.md

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DIST_DIR="${ROOT_DIR}/dist"
PUBLISH_TMP="${ROOT_DIR}/.publish_tmp"
VERSION="1.0.0"

echo "==== Step 1: 构建所有模块（wheel） ===="
cd "${ROOT_DIR}"
./build_all.sh

echo "==== Step 2: 准备发布目录 ===="
rm -rf "${PUBLISH_TMP}"
mkdir -p "${PUBLISH_TMP}/dist"

echo "  -> 复制 dist/*.whl 到发布目录"
cp "${DIST_DIR}"/*.whl "${PUBLISH_TMP}/dist/" 2>/dev/null || echo "  ⚠️ 未找到 dist/*.whl，请确认 build_all.sh 是否成功。"

echo "  -> 复制 tests 目录到发布目录"
cp -r "${ROOT_DIR}/tests" "${PUBLISH_TMP}/tests"

README_PUBLISH="${PUBLISH_TMP}/README_PUBLISH.md"

echo "==== Step 3: 生成启动说明 README_PUBLISH.md ===="
cat > "${README_PUBLISH}" << 'EOF'
# Auto Engine 发布包使用说明

本压缩包包含：

- `dist/`：构建好的 wheel 包
  - `auto_engine_desktop-1.0.0-py3-none-any.whl`（桌面端 SDK，纯 Python 无加密；可选依赖：`pip install auto_engine_desktop[uiautomation]` 安装 bee-uiautomation）
  - `engine_core-*.whl`（引擎核心，纯 Python 无加密、无 C++ 编译）
  - auto-engine-api、auto-engine-bridge 等
- `tests/`：WebSocket 端到端联调示例
  - 服务端（机器人）示例：`tests/src/wy_robot_websocket.py`
  - 客户端（测试用例）示例：`tests/cloud_engine_webdriver_tests_robot_websocket.py`

## 一、环境准备

1. 建议使用 Python 3.8+（支持 3.7–3.11）
2. 创建并激活虚拟环境（可选但推荐）：

```bash
python3 -m venv venv
source venv/bin/activate  # Windows 使用 venv\Scripts\activate
```

3. 安装所有 wheel 包：

```bash
cd <解压后的根目录>
pip install dist/*.whl
```

如需 Windows UI 自动化能力，可额外安装桌面 SDK 的可选依赖：

```bash
pip install "auto_engine_desktop[uiautomation]"
```

## 二、启动 WebSocket 服务端（机器人）

在解压根目录执行：

```bash
cd <解压后的根目录>
python3 tests/src/wy_robot_websocket.py
```

说明：

- 该脚本使用 `CloudEngineCore` + WebSocket 通道启动一个机器人服务端；
- 默认监听地址通常为 `ws://0.0.0.0:8765`，客户端将通过 `ws://127.0.0.1:8765` 连接（见测试用例中的 WS_URL）。

## 三、运行 WebSocket 客户端测试用例

在另一个终端窗口中（确保服务端已启动）执行：

```bash
cd <解压后的根目录>
python3 tests/cloud_engine_webdriver_tests_robot_websocket.py
```

该脚本将：

- 通过 `engine_api` / `engine_core` 调用远端自动化能力；
- 连接上一步启动的 WebSocket 机器人；
- 演示打开网页、查找元素、输入文本等操作。

如需调整测试参数（例如 WebSocket 地址、目标机器人 ID 等），可编辑：

- `tests/cloud_engine_webdriver_tests_robot_websocket.py` 顶部的常量（如 `WS_URL`、`TARGET_ID`）
- `tests/src/wy_robot_websocket.py` 中的配置类（如 `WyRobotWebSocketConfig`）

## 四、常见问题

1. **找不到模块（ModuleNotFoundError）**
   - 确认已经在当前环境执行过：
     ```bash
     pip install dist/*.whl
     ```
   - 确认当前终端已激活正确的虚拟环境。

2. **WebSocket 连接失败**
   - 确认服务端脚本 `tests/src/wy_robot_websocket.py` 已经启动且无异常；
   - 确认 `WS_URL` 与服务端监听地址一致（特别是端口和 IP）。

3. **Windows 权限问题**
   - 使用管理员权限运行终端，或以管理员方式启动 IDE；
   - 确保防火墙未拦截当前 Python 进程的网络访问。

如需进一步集成到 CI/CD 或容器环境，可在拉取仓库后：

```bash
./build_all.sh      # 构建所有 wheel
./publish.sh        # 生成发布 zip（当前脚本）
```

生成的 zip 中结构与本说明一致。

EOF

echo "==== Step 4: 打包为 zip ===="
cd "${PUBLISH_TMP}"
ZIP_NAME="auto-engine-publish-${VERSION}.zip"
zip -r "${ZIP_NAME}" . > /dev/null
mv "${ZIP_NAME}" "${DIST_DIR}/"

cd "${ROOT_DIR}"
echo "发布包已生成: ${DIST_DIR}/${ZIP_NAME}"

