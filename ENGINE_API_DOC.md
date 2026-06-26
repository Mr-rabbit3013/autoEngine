# EngineApi 接口文档

EngineApi 是 AutoEngine 的自动化引擎 API 层，提供统一的 UI 自动化、元素选择、远程调用、窗口管理等能力。本文档描述各模块的接口定义及使用示例。

---

## 目录

1. [快速开始](#1-快速开始)
2. [模块结构](#2-模块结构)
3. [Selector 选择器](#3-selector-选择器)
4. [Automator UI 自动化](#4-automator-ui-自动化)
5. [Remote 远程调用](#5-remote-远程调用)
6. [Windows 窗口管理](#6-windows-窗口管理)
7. [Events 事件处理](#7-events-事件处理)
8. [App 应用连接](#8-app-应用连接)
9. [接口示例与用例](#9-接口示例与用例)

---

## 1. 快速开始

### 1.1 导入方式

```python
# 方式一：从 engine_api 主入口导入（推荐）
from engine_api import (
    By, BySelector,
    click, touch, touch_by_selector, text, get_text, exists, wait,
    open_url, snapshot, back, home, recent,
    find_windows_by_keyword, maximize_window,
)

# 方式二：按模块导入
from engine_api.selector.by import By
from engine_api.selector.selector import BySelector
from engine_api.selector import selector_dict_to_selector
from engine_api.automator.uiautomation import click, touch_by_selector, text, exists
from engine_api.automator.click_event_type import ClickEvent
from engine_api.windows import find_windows_by_keyword, maximize_window
from engine_api.remote.remote_controller import invoke_native_method, called_remote_function
from engine_api.remote.remote_object import RemoteObject
```

### 1.2 前置条件

多数 API 依赖 `cloud_rpa_context` 中的 `engine_current_client`、`current_devices_id`、`engine_client` 等上下文。需先通过 EngineCore 建立与设备的连接（如 WebSocket），并完成引擎上下文初始化，否则会抛出 `ValueError('... engine value error')`。

---

## 2. 模块结构

```
EngineApi/engine_api/
├── __init__.py          # 主入口，导出 automator、selector、windows
├── app.py               # 应用连接
├── automator/           # UI 自动化
│   ├── __init__.py
│   ├── click_event_type.py   # 点击事件枚举
│   └── uiautomation.py       # UI 操作函数
├── events/              # 事件处理
│   └── __init__.py
├── remote/              # 远程调用
│   ├── __init__.py
│   ├── remote_context.py
│   ├── remote_controller.py
│   └── remote_object.py
├── selector/            # 元素选择器
│   ├── __init__.py
│   ├── by.py
│   └── selector.py
└── windows/             # 窗口管理
    └── __init__.py
```

---

## 3. Selector 选择器

### 3.1 By（静态选择器工厂）

`By` 通过静态方法创建选择器，适用于桌面端、Web、移动端等多种引擎。

| 方法 | 签名 | 说明 |
|------|------|------|
| `text` | `(textValue: str)` | 精确匹配文本 |
| `text_contains` | `(substring: str)` | 文本包含 |
| `text_starts_with` | `(substring: str)` | 文本以…开头 |
| `text_ends_with` | `(substring: str)` | 文本以…结尾 |
| `res` | `(resourceName: str)` | 资源 ID（如 `id` 属性） |
| `desc` | `(contentDescription: str)` | 内容描述 |
| `desc_contains` | `(substring: str)` | 描述包含 |
| `desc_starts_with` | `(substring: str)` | 描述以…开头 |
| `desc_ends_with` | `(substring: str)` | 描述以…结尾 |
| `clazz` | `(className: str)` | 类名 |
| `xpath` | `(xpath)` | XPath 表达式 |
| `tag` | `(tag: str)` | 标签名 |
| `tag_contains` | `(substring: str)` | 标签包含 |
| `tag_starts_with` | `(substring: str)` | 标签以…开头 |
| `tag_ends_with` | `(substring: str)` | 标签以…结尾 |
| `index` | `(index: int)` | 索引（从 0 开始） |
| `depth` | `(depth: int)` | 深度 |
| `checkable` | `(isCheckable: bool)` | 是否可勾选 |
| `checked` | `(isChecked: bool)` | 是否已勾选 |
| `clickable` | `(isClickable: bool)` | 是否可点击 |
| `enabled` | `(isEnabled: bool)` | 是否启用 |
| `focusable` | `(isFocusable: bool)` | 是否可聚焦 |
| `focused` | `(isFocused: bool)` | 是否已聚焦 |
| `long_clickable` | `(isLongClickable: bool)` | 是否可长按 |
| `scrollable` | `(isScrollable: bool)` | 是否可滚动 |
| `selected` | `(isSelected: bool)` | 是否已选中 |
| `pkg` | `(applicationPackage: str)` | 应用包名 |
| `has_child` | `(childSelector: BySelector)` | 包含子选择器 |
| `has_descendant` | `(descendantSelector: BySelector, maxDepth=1)` | 包含后代选择器 |
| `copy` | `(original: BySelector)` | 复制选择器 |
| `get_class_name` | `()` | 获取类名 |

**示例：**

```python
from engine_api.selector.by import By

# 精确文本
sel = By.text("立即购买")

# 文本包含
sel = By.text_contains("提交订单")

# 资源 ID
sel = By.res("q")

# XPath
sel = By.xpath('//*[@id="q"]')

# 类名 + 索引
sel = By.clazz('cardContainer--CwazTl0O').index(0)

# 链式组合
sel = By.desc('账号名/邮箱/手机号')
```

### 3.2 BySelector（链式选择器）

`BySelector` 继承自基类，支持链式调用，用法与 `By` 类似，通过实例方法构建。

```python
from engine_api.selector.selector import BySelector

selector = BySelector()
selector = selector.text("登录").clickable(True).index(0)
```

### 3.3 selector_dict_to_selector

将字典转为 `BySelector`，便于从配置或 JSON 动态构建选择器。

```python
from engine_api.selector import selector_dict_to_selector

# 支持的键：id→res, text, desc, class→clazz, xpath, tag, index,
# tagContains, tagStartsWith, tagEndsWith, descContains, descStartsWith, descEndsWith,
# textContains, textStartsWith, textEndsWith
config = {"text": "登录", "index": 0}
selector = selector_dict_to_selector(config)
```

---

## 4. Automator UI 自动化

### 4.1 ClickEvent 点击事件枚举

```python
from engine_api.automator.click_event_type import ClickEvent

ClickEvent.CLICK          # "left_click"  左键单击
ClickEvent.RIGHT_CLICK     # "right_click" 右键单击
ClickEvent.MIDDLE_CLICK    # "middle_click" 中键单击
ClickEvent.DOUBLE_CLICK    # "double_click" 左键双击

# 获取描述
ClickEvent.get_event_description(ClickEvent.CLICK)  # "鼠标左键单击事件"
```

### 4.2 点击与触摸

| 函数 | 签名 | 说明 |
|------|------|------|
| `click` | `(pos, times=1, click_event='left_click')` | 在坐标处点击 |
| `click_by_selector` | `(selector, times=1, timeout=10.0, click_event='left_click')` | 按选择器点击 |
| `touch` | `(pos, times=1)` | 触摸坐标 |
| `touch_by_selector` | `(selector, times=1, timeout=10.0)` | 按选择器触摸 |
| `hover` | `(pos)` | 悬停坐标 |
| `hover_by_selector` | `(selector, timeout=10.0)` | 按选择器悬停 |

**示例：**

```python
from engine_api.selector.by import By
from engine_api.automator.uiautomation import touch_by_selector, click_by_selector
from engine_api.automator.click_event_type import ClickEvent

# 按文本点击
touch_by_selector(By.text("立即购买"), timeout=15.0)

# 右键点击
click_by_selector(By.res("menu"), click_event=ClickEvent.RIGHT_CLICK)
```

### 4.3 滑动与拖动

| 函数 | 签名 | 说明 |
|------|------|------|
| `swipe` | `(pos, steps)` | 滑动，pos=(start_x, start_y, end_x, end_y) |
| `swipe_by_points` | `(point_array, steps)` | 按点数组滑动 |
| `drag` | `(pos, steps)` | 拖动 |
| `drag_by_points` | `(point_array, steps)` | 按点数组拖动 |

**示例：**

```python
from engine_api.automator.uiautomation import swipe

swipe((300, 100, 300, 1500), 200)  # 向下滑动
```

### 4.4 文本与属性

| 函数 | 签名 | 说明 |
|------|------|------|
| `text` | `(selector, text, timeout=10.0)` | 输入文本 |
| `get_text` | `(selector, timeout=10.0)` | 获取文本 |
| `get_property` | `(selector, property, timeout=10.0)` | 获取属性 |
| `exists` | `(selector, timeout=10.0)` | 元素是否存在 |
| `wait` | `(selector, timeout=10.0)` | 等待元素出现 |

**示例：**

```python
from engine_api.selector.by import By
from engine_api.automator.uiautomation import text, get_text, exists, wait

selector = By.xpath('//*[@id="q"]')
text(selector, '输入字段')
content = get_text(selector)
if exists(selector, timeout=5.0):
    wait(selector, timeout=10.0)
```

### 4.5 元素树操作

| 函数 | 签名 | 说明 |
|------|------|------|
| `get_parents` | `(selector, timeout=10.0)` | 获取父元素列表 |
| `get_child` | `(selector, index, timeout=10.0)` | 获取第 index 个子元素 |
| `get_children_count` | `(selector, timeout=10.0)` | 子元素数量 |
| `get_selector_count` | `(selector, timeout=10.0)` | 匹配元素数量 |

### 4.6 设备与导航

| 函数 | 签名 | 说明 |
|------|------|------|
| `home` | `()` | 模拟 Home 键 |
| `back` | `()` | 模拟返回键 |
| `recent` | `()` | 模拟最近任务键 |
| `start_app` | `(packageName, app_args)` | 启动应用 |
| `open_url` | `(url)` | 打开 URL |

### 4.7 截图与转储

| 函数 | 签名 | 说明 |
|------|------|------|
| `snapshot` | `(path="")` | 截屏并保存 |
| `get_snapshot_file_key` | `()` | 获取快照文件 key |
| `get_screen_shot` | `()` | 获取截图 |
| `dump` | `(path="")` | 转储 UI 层次 |
| `save_element_screenshot` | `(selector, save_path, timeout=10.0)` | 保存元素截图 |

### 4.8 其他

| 函数 | 签名 | 说明 |
|------|------|------|
| `preload_engine` | `(shell_cmd, args)` | 预加载引擎 |
| `find_node_by_child_has_key` | `(text='')` | 按子节点 key 查找节点 |
| `find_node_by_key` | `(text='')` | 按节点 key 查找节点 |
| `execute_shell_command` | `(shell)` | 执行 shell 命令 |
| `find_selector_by_ocr` | `(byText)` | 通过 OCR 查找选择器 |
| `get_display_width` | `()` | 屏幕宽度 |
| `get_display_height` | `()` | 屏幕高度 |
| `send_keyboard` | `(key_text)` | 向焦点控件发送键盘输入 |
| `upload_files` | `(selector, file_paths, timeout=10.0)` | 上传文件 |

---

## 5. Remote 远程调用

### 5.1 invoke_native_method

调用本地（设备端）方法。

```python
invoke_native_method(
    obj=None,
    packageName=None,
    className=None,
    methodName=None,
    parameterTypes=None,
    params=None
) -> str
```

**示例：**

```python
from engine_api.remote.remote_controller import invoke_native_method

result = invoke_native_method(
    className='desktop_client.llm_tests.test_remote_api',
    methodName='get_dom_tree',
    parameterTypes=['str', 'str'],
    params=['test_code', 'hello from cloud']
)
```

### 5.2 invoke_native_ui_method

调用本地 UI 方法（在主线程执行）。

```python
invoke_native_ui_method(
    obj=None,
    packageName=None,
    className=None,
    methodName=None,
    parameterTypes=None,
    params=None
) -> str
```

### 5.3 called_remote_function 装饰器

将 Python 函数包装为远程调用，实际在设备端执行对应 Java 方法。

```python
from engine_api.remote.remote_controller import called_remote_function
from engine_api.remote.remote_object import RemoteObject

class TestRemoteObject(RemoteObject):
    def __init__(self):
        self.cls_name = 'TestRemoteObject'
        self.package_name = 'desktop_client.llm_tests.test_remote_api'
        super().__init__(self.package_name, self.cls_name)

    @called_remote_function
    def print_obj(self, world):
        return

    @called_remote_function
    def get_native_string(self):
        return

# 使用
obj = TestRemoteObject()
obj.print_obj("this is message from cloud")
print(obj.get_native_string())
```

可选属性：`@error_callback`、`@error_done_step_route`、`@raise_step_exception`、`@func_error_replay_time`、`@is_error_will_reload_route`。

### 5.4 called_remote_in_main_looper_function

在主线程 Looper 中执行远程调用，适用于 UI 更新等场景。

### 5.5 RemoteObject

封装与 Java 对象交互。

```python
from engine_api.remote.remote_object import RemoteObject

class MyRemote(RemoteObject):
    def __init__(self):
        super().__init__('com.example', 'MyClass', is_create_new_obj=True, init_func='')

# create_new_remote_object(*args, **kwargs)  # 创建新 Java 对象
# get_remote_instance(*args, **kwargs)      # 获取已有实例
# get_java_obj_point()                      # 获取 Java 对象指针
# append_attr(key, value)                   # 添加/更新属性
```

### 5.6 远程上下文

```python
from engine_api.remote.remote_context import (
    sync_local_to_remote_context,
    callback_context_to_local,
    assignment_context_finished,
)
```

---

## 6. Windows 窗口管理

| 函数 | 签名 | 说明 |
|------|------|------|
| `find_windows_by_keyword` | `(keyword)` | 查找标题包含关键字的窗口 |
| `split_window_app_window` | `(window_left_app, window_right_app)` | 分屏显示两个应用 |
| `maximize_window` | `(window_title)` | 最大化指定窗口 |

**示例：**

```python
from engine_api.windows import find_windows_by_keyword, maximize_window

windows = find_windows_by_keyword("Chrome")
maximize_window("Chrome")
```

---

## 7. Events 事件处理

```python
from engine_api.events import event_handler

@event_handler
def on_task_complete(data):
    print("任务完成:", data)

# 获取已注册函数
func = event_handler.get("on_task_complete")
```

---

## 8. App 应用连接

```python
from engine_api.app import connect_robot

# 连接机器人（需配置 app_configs：access_key_id, access_key_secret, instance_id, rpc_share_key）
connect_robot(target_id='robot123', connect_way='mqtt')
```

> 注意：`connect_way` 目前仅支持 `'mqtt'`，且需提供有效的 `target_id`。

---

## 9. 接口示例与用例

### 9.1 淘宝优惠券下单流程

```python
from engine_api.selector.by import By
from engine_api.automator.uiautomation import open_url, touch_by_selector
from engine_core import finish_script, cloud_rpa_context
from engine_core.app import async_main_with_websocket
from engine_core.client_devices_manager import client_device_manager

WS_URL = "ws://127.0.0.1:8765"
TARGET_ID = "robot_target_id"

def switch_web_robot():
    robot_list = list(client_device_manager.engine_robot_clients.get(
        cloud_rpa_context.current_devices_id
    ).keys())
    for robot_type in robot_list:
        if robot_type.lower().endswith("webdriver"):
            client_device_manager.switch_engine_context_by_engine_id(robot_type)
            break

def main():
    open_url("https://item.taobao.com/item.htm?id=600254519991")
    time.sleep(3)

    touch_by_selector(By.text("35元券1张❤自助充值/有效期长"), timeout=15.0)
    time.sleep(2)

    touch_by_selector(By.text("立即购买"), timeout=15.0)
    time.sleep(3)

    touch_by_selector(By.text_contains("提交订单"), timeout=20.0)

if __name__ == "__main__":
    async_main_with_websocket(targetId=TARGET_ID, ws_url=WS_URL)
    switch_web_robot()
    main()
    finish_script(json.dumps({"SIRIUS": {"completionProgress": 100, "taskStatus": True}}))
```

### 9.2 淘宝搜索与登录

```python
from engine_api.selector.by import By
from engine_api.automator.uiautomation import (
    open_url, text, touch_by_selector, swipe,
    get_property, find_node_by_key, find_node_by_child_has_key,
    get_selector_count,
)

open_url("https://www.taobao.com")

# 通过资源 ID 输入
selector = By.res('q')
text(selector, '输入字段')

# 通过 XPath 输入
selector = By.xpath('//*[@id="q"]')
text(selector, '输入字段2')

# 滑动
swipe((300, 100, 300, 1500), 200)

# 点击登录（随机选择一种方式）
selector = By.text_contains('登录')
touch_by_selector(selector)
# 或
selector = By.text('立即登录')
touch_by_selector(selector)

# 输入账号
selector = By.desc('账号名/邮箱/手机号')
text(selector, '123552342')

# 按类名遍历
selector = By.clazz('cardContainer--CwazTl0O')
count = get_selector_count(selector, 10.0)
for index in range(count):
    sel = By.clazz('cardContainer--CwazTl0O').index(index)
    touch_by_selector(sel)
```

### 9.3 文件上传

```python
from engine_api.selector.by import By
from engine_api.automator.uiautomation import upload_files

# 单文件
selector = By.res('file-upload')
upload_files(selector, '/path/to/file.png')

# 多文件（WebDriver 引擎）
selector = By.xpath('//input[@type="file"]')
upload_files(selector, ['/path/to/file1.png', '/path/to/file2.jpg'])
```

### 9.4 元素截图

```python
from engine_api.selector.by import By
from engine_api.automator.uiautomation import save_element_screenshot

selector = By.res('logo')
save_element_screenshot(selector, './logo.png')

selector = By.xpath('//img[@class="banner"]')
save_element_screenshot(selector, './banner.png', timeout=15.0)
```

### 9.5 远程对象调用

```python
from engine_api.remote.remote_controller import invoke_native_method, called_remote_function
from engine_api.remote.remote_object import RemoteObject

# 直接调用
result = invoke_native_method(
    className='desktop_client.llm_tests.test_remote_api',
    methodName='get_dom_tree',
    parameterTypes=['str', 'str'],
    params=['test_code', 'hello from cloud']
)

# 通过 RemoteObject + 装饰器
class TestRemoteObject(RemoteObject):
    def __init__(self):
        super().__init__('desktop_client.llm_tests.test_remote_api', 'TestRemoteObject')

    @called_remote_function
    def print_obj(self, world):
        return

    @called_remote_function
    def get_native_string(self):
        return

obj = TestRemoteObject()
obj.print_obj("message from cloud")
print(obj.get_native_string())
```

### 9.6 字典转选择器

```python
from engine_api.selector import selector_dict_to_selector

config = {
    "textContains": "登录",
    "index": 0,
}
selector = selector_dict_to_selector(config)
touch_by_selector(selector)
```

---

## 附录：错误说明

| 错误信息 | 原因 |
|----------|------|
| `ValueError('By engine value error')` | 未正确初始化 `cloud_rpa_context` 或引擎上下文 |
| `ValueError('uiautomation engine value error')` | 同上，uiautomation 模块未就绪 |
| `ValueError('windows engine value error')` | 同上，windows 模块未就绪 |
| `ValueError('engine value error')` | remote 相关上下文未就绪 |
| `ValueError("Target ID cannot be empty")` | `connect_robot` 的 `target_id` 为空 |
| `ValueError(f"Unsupported connection way: {connect_way}")` | `connect_robot` 的 `connect_way` 不支持 |
| `TypeError("The 'keys' parameter must be a dictionary.")` | `selector_dict_to_selector` 传入非字典 |

---

*文档版本：1.0 | 基于 EngineApi/engine_api 代码生成*
