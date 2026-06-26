# Auto Engine

云引擎 RPA 框架：由 **DesktopClientSdk**、**EngineApi**、**EngineBridge**、**EngineCore** 四个模块组成的桌面自动化与云端任务执行体系。

---

## 一、模块概览

| 模块 | 包名 | 职责 |
|------|------|------|
| **DesktopClientSdk** | `desktop_client` / AutoRobot | 桌面端客户端 SDK：云连接、消息通道、脚本执行入口、WebDriver/Automator 驱动封装 |
| **EngineApi** | `engine_api` | 统一自动化 API：选择器、UI 自动化、事件、远程调用等抽象接口 |
| **EngineBridge** | `engine_bridge` | 桥接层：云上下文、数据序列化、各端（WebDriver/Automator/Android）对 EngineApi 的适配 |
| **EngineCore** | `engine_core` | 引擎核心：WebSocket 驱动、任务路由、RPA 运行时、与云端/DesktopClient 的对接 |

---

## 二、架构关系

```
                    ┌─────────────────────────────────────────────────────────┐
                    │                      云端 / 控制台                        │
                    └───────────────────────────┬─────────────────────────────┘
                                                │ WebSocket
                                                ▼
┌───────────────────────────────────────────────────────────────────────────────────────────────┐
│  DesktopClientSdk (桌面端 SDK)                                                                   │
│  ├── cloud_engine_core     云引擎核心封装（初始化、连接、保活）                                    │
│  ├── clients               通信客户端（ WebSocket CloudEngineClient）                      │
│  ├── communications        通信适配器（WebSocketComm）、观察者                        │
│  ├── execute               脚本执行（execute_script_mode）                                      │
│  ├── drivers               WebDriver / Automator 等驱动实现                                      │
│  └── api / models / ...    对外 API、协议模型、回调                                                │
└───────────────────────────────────────────┬───────────────────────────────────────────────────┘
                                             │ 依赖
                    ┌────────────────────────┼────────────────────────┐
                    ▼                        ▼                        ▼
┌──────────────────────────┐  ┌──────────────────────────┐  ┌──────────────────────────┐
│  EngineCore              │  │  EngineBridge             │  │  EngineApi                │
│  引擎核心                 │  │  桥接与数据层              │  │  统一自动化 API           │
│  ├── engine_impl         │  │  ├── cloud_bridge         │  │  ├── selector            │
│  │   ├── app.py          │  │  │   (EngineContext,      │  │  ├── automator           │
│  │   ├── mqtt_driver     │  │  │    TextUtils,          │  │  ├── windows             │
│  │   ├── websocket_driver│  │  │    data_cast, ...)     │  │  ├── events              │
│  │   ├── engine_*        │  │  ├── engine_*_bridge     │  │  └── remote              │
│  │   └── drivers         │  │  │   (WebDriver/Automator│  │                          │
│  ├── engine_route        │  │  │    /Android 适配)     │  │  被 Bridge 与 Desktop    │
│  └── client_devices_*    │  │  └── ...                 │  │  Client 共同使用          │
└──────────────────────────┘  └──────────────────────────┘  └──────────────────────────┘
```

- **DesktopClientSdk**：部署在机器人/桌面环境，负责与云端建连、收任务、执行脚本，并调用 EngineCore / EngineBridge / EngineApi 完成实际执行。
- **EngineCore**：提供 MQTT/WebSocket 客户端驱动、RPA 运行上下文、任务路由；可被 DesktopClientSdk 或其它宿主使用。
- **EngineBridge**：提供 `EngineContext`、`TextUtils`、`NormalResponse`、`data_cast` 等云侧协议与数据转换，并封装各端对 EngineApi 的调用。
- **EngineApi**：与具体运行时解耦的自动化 API（选择器、uiautomation、windows、events、remote），供 Bridge 与 DesktopClient 统一调用。

---

## 三、各模块说明

### 3.1 DesktopClientSdk

- **路径**：`DesktopClientSdk/`
- **包**：`desktop_client`（发布名可为 AutoBeeRobot 等）
- **作用**：桌面端云引擎客户端，负责：
  - 通过 **MQTT** 或 **WebSocket** 与云端建连并保活主进程；
  - 接收任务消息，解析为 `flowData`，执行脚本（`process_flow_data` → `handle_run_script`）；
  - 管理 WebDriver / Automator 等驱动，调用 EngineApi / EngineBridge 执行具体自动化。
- **入口**：`python -m desktop_client`（见 `desktop_client/__main__.py`），或通过 `RobotLauncher` / `robot_websocket_start` 等启动。
- **构建**：支持 Cython 编译、PyArmor 加密等，见 `DesktopClientSdk/README.md`。

### 3.2 EngineApi

- **路径**：`EngineApi/`
- **包**：`engine_api`
- **作用**：与具体运行时无关的自动化 API 层，包括：
  - **selector**：元素选择器、`by` 等；
  - **automator**：uiautomation 封装；
  - **windows**：Windows 相关 API；
  - **events**：事件封装；
  - **remote**：远程调用相关。
- **使用方**：EngineBridge 各端桥接、DesktopClientSdk 的 ext_modules 等，通过 `engine_api` 统一调用。

### 3.3 EngineBridge

- **路径**：`EngineBridge/`
- **包**：`engine_bridge`
- **作用**：
  - **cloud_bridge**：云侧通用能力——`EngineContext`、`TextUtils`、`NormalResponse`、`ParametersDTO`、`data_cast`（序列化/反序列化、CustomJSONEncoder）等，被 DesktopClientSdk 与 EngineCore 共同使用；
  - **engine_webdriver_bridge** / **engine_automator_bridge** / **engine_android_bridge**：各端对 EngineApi 的适配，供 EngineCore / 脚本执行时调用。
- **依赖**：EngineApi；被 EngineCore、DesktopClientSdk 依赖。

### 3.4 EngineCore

- **路径**：`EngineCore/`
- **包**：`engine_core`
- **作用**：RPA 引擎核心，包括：
  - **engine_impl**：`app.py`（回调与启动）、MQTT/WebSocket 驱动、`engine_client_adapter`、`engine_context_impl`、`engine_func_remote_call`、`engine_remote_impl`、`cloud_rpa_route_impl` 等；
  - **engine_route**：RPA 运行上下文、路由；
  - **client_devices_manager**：设备/客户端管理。
- **依赖**：EngineBridge（`engine_bridge.cloud_bridge`、`EngineContext` 等）、EngineApi（通过 Bridge 间接使用）；可与 DesktopClientSdk 配合作为“云端下发的任务”的执行端。

---

## 四、依赖关系小结

- **DesktopClientSdk** 依赖 **EngineBridge**（含 cloud_bridge）、可选依赖 **EngineApi**（如 data_collector 中的 find_node_by_key）。
- **EngineCore** 依赖 **EngineBridge**（cloud_bridge、EngineContext 等）。
- **EngineBridge** 依赖 **EngineApi**，并为 EngineCore / DesktopClientSdk 提供统一数据模型与各端桥接。

安装与开发时需保证 **EngineApi → EngineBridge → EngineCore** 及 **DesktopClientSdk** 的依赖顺序（若分包安装）。

---

## 五、快速开始

### 5.1 环境要求

- Python 3.7+（推荐 3.8–3.11）
- 各模块 `setup.py` 中声明的依赖（如 Cython、setuptools 等，按需安装）

### 5.2 安装（开发态）

在仓库根目录或各模块目录下：

```bash
# 建议顺序：EngineApi → EngineBridge → EngineCore → DesktopClientSdk
pip install -e EngineApi
pip install -e EngineBridge
pip install -e EngineCore
pip install -e DesktopClientSdk
```

或按项目提供的统一安装脚本/文档执行。

### 5.3 运行桌面端（MQTT / WebSocket）

```bash
# 以 desktop_client 入口为例（参数需按实际环境配置）
python -m desktop_client \
  --robot_id=xxx \
  --server_uri=xxx \
  --connect_type=mqtt \
  ...
```

WebSocket 模式可使用 `robot_websocket_start` 或 `desktop_client` 的 WebSocket 配置。启动后主进程会通过 `wait_until_shutdown()` 保活，直至收到退出信号。

---

## 六、目录结构简览

```
auto-engine/
├── DesktopClientSdk/          # 桌面端 SDK
│   ├── desktop_client/       # 主包
│   │   ├── clients/          # CloudEngineClient、WebSocketCloudEngineClient、server_client
│   │   ├── communications/   # MQTT/WebSocket 适配器、观察者
│   │   ├── cloud_engine_core.py
│   │   ├── execute/          # 脚本执行
│   │   ├── drivers/          # WebDriver、Automator 等
│   │   └── ...
│   ├── robot_websocket_start/
│   ├── startup_scripts/
│   └── README.md
├── EngineApi/                 # 统一自动化 API
│   └── engine_api/
│       ├── selector/
│       ├── automator/
│       ├── windows/
│       ├── events/
│       └── remote/
├── EngineBridge/              # 桥接与云侧数据层
│   └── engine_bridge/
│       ├── cloud_bridge/      # EngineContext, TextUtils, data_cast, ...
│       ├── engine_webdriver_bridge/
│       ├── engine_automator_bridge/
│       └── engine_android_bridge/
├── EngineCore/                # 引擎核心
│   └── engine_core/
│       ├── engine_impl/       # app, mqtt_driver, websocket_driver, engine_*_impl
│       ├── engine_route/
│       └── ...
└── README.md                  # 本文档
```

---

## 七、文档与构建

- **DesktopClientSdk**：构建、加密、排错见 `DesktopClientSdk/README.md`、`README_DEPLOY_NOW.md` 等。
- **EngineApi**：见 `EngineApi/README.md`。
- **EngineBridge**：Cython 构建见 `EngineBridge/README_CYTHON_BUILD.md`（若有）。
- **EngineCore**：通过 `setup.py` 使用 Cython 编译部分 `engine_impl`，产物为 `.so`，见 `EngineCore/setup.py`。

---

## 八、许可证与联系

- 各模块采用 Apache License 2.0 或项目内声明的许可证。
- 技术支持：autobee-server@autobeeagent.com
