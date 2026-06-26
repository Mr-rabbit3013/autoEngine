# Desktop Client SDK API 文档

## 概述

Desktop Client SDK 提供了端侧自动化操作的统一 API 接口，支持桌面应用（Windows UI Automation）和 Web 应用（WebDriver）两种自动化引擎。通过引擎代理机制，可以动态切换使用不同的自动化引擎，实现统一的 API 调用。

## 目录结构

```
desktop_client/api/
├── __init__.py              # API 模块入口
├── by.py                    # By 类，提供选择器创建方法
├── by_selector.py           # BySelector 类，选择器实现
├── click_event_type.py      # 点击事件类型枚举
├── engine_proxy.py          # 引擎代理，统一 API 接口
├── app/                     # 桌面应用自动化模块
│   ├── __init__.py
│   └── automator.py          # 桌面应用自动化 API
├── web/                     # Web 自动化模块
│   ├── __init__.py
│   └── automator.py          # WebDriver 自动化 API
└── windows/                 # Windows 特定功能模块
    └── __init__.py           # Windows 窗口操作 API
```

---

## 快速开始

### 导入模块

```python
# 方式1: 使用引擎代理（推荐，自动适配不同引擎）
from auto_engine_client.api.engine_proxy import (
    click, click_by_selector, text, get_text,
    exists, wait, snapshot, dump, open_url
)
from auto_engine_client.api.by import By
from auto_engine_client.api.click_event_type import ClickEvent

# 方式2: 使用特定引擎的 API
# 桌面应用自动化
from auto_engine_client.api.app.automator import (
    click, click_by_selector, text, get_text
)

# Web 自动化
from auto_engine_client.api.web.automator import (
    click, click_by_selector, text, get_text
)
```

### 设置引擎

```python
from auto_engine_client.api.engine_proxy import set_engine, get_engine_type

# 设置为 WebDriver 引擎
set_engine('webdriver')

# 设置为 Automator 引擎（桌面应用）
set_engine('automator')

# 获取当前引擎类型
current_engine = get_engine_type()  # 返回 'webdriver' 或 'automator'
```

---

## 核心概念

### 1. 选择器 (BySelector)

选择器用于定位页面元素，支持多种定位方式。

#### 创建选择器

```python
from auto_engine_client.api.by import By

# 通过文本定位
selector = By.text("登录")

# 通过文本包含
selector = By.text_contains("登录")

# 通过文本开头
selector = By.text_starts_with("登")

# 通过文本结尾
selector = By.text_ends_with("录")

# 通过类名
selector = By.clazz("Button")

# 通过描述（content-desc）
selector = By.desc("登录按钮")

# 通过描述包含
selector = By.desc_contains("登录")

# 通过资源ID
selector = By.res("login_button")

# 通过包名
selector = By.pkg("com.example.app")

# 通过 XPath
selector = By.xpath("//button[@id='login']")

# 通过标签
selector = By.tag("button")

# 通过索引
selector = By.index(0)

# 组合条件
selector = By.text("登录").clazz("Button").clickable(True)
```

#### 选择器属性

```python
# 布尔属性
selector = By.text("按钮").clickable(True)      # 可点击
selector = By.text("按钮").enabled(True)        # 已启用
selector = By.text("按钮").focusable(True)      # 可获得焦点
selector = By.text("按钮").focused(True)        # 已获得焦点
selector = By.text("按钮").checkable(True)      # 可勾选
selector = By.text("按钮").checked(True)        # 已勾选
selector = By.text("按钮").selected(True)       # 已选中
selector = By.text("按钮").scrollable(True)     # 可滚动
selector = By.text("按钮").long_clickable(True)  # 可长按

# 深度控制
selector = By.text("按钮").depth(1, 3)         # 深度范围 1-3
selector = By.text("按钮").min_depth(1)        # 最小深度
selector = By.text("按钮").max_depth(3)        # 最大深度

# 子元素/后代元素
child_selector = By.text("子元素")
selector = By.text("父元素").has_child(child_selector)
selector = By.text("父元素").has_descendant(child_selector, max_depth=2)
```

### 2. 点击事件类型 (ClickEvent)

```python
from auto_engine_client.api.click_event_type import ClickEvent

# 可用的事件类型
ClickEvent.CLICK          # 左键单击 (默认)
ClickEvent.RIGHT_CLICK    # 右键单击
ClickEvent.MIDDLE_CLICK   # 中键单击
ClickEvent.DOUBLE_CLICK   # 左键双击
```

---

## API 参考

### 引擎管理

#### `set_engine(engine_type: str) -> bool`

设置当前使用的引擎。

**参数**:
- `engine_type` (str): 引擎类型，`'webdriver'` 或 `'automator'`

**返回**: `bool` - 是否设置成功

**示例**:
```python
from auto_engine_client.api.engine_proxy import set_engine

set_engine('webdriver')   # 切换到 WebDriver 引擎
set_engine('automator')   # 切换到 Automator 引擎
```

#### `get_engine_type() -> str`

获取当前引擎类型。

**返回**: `str` - 当前引擎类型字符串 (`'webdriver'` 或 `'automator'`)

**示例**:
```python
from auto_engine_client.api.engine_proxy import get_engine_type

engine_type = get_engine_type()
print(f"当前引擎: {engine_type}")
```

#### `get_current_engine()`

获取当前引擎实例。

**返回**: 当前引擎实例对象

---

### 点击操作

#### `click(x, y, times: int = 1, click_event: (ClickEvent, str) = ClickEvent.CLICK) -> bool`

在指定坐标位置执行点击操作。

**参数**:
- `x` (int/float): X 坐标
- `y` (int/float): Y 坐标
- `times` (int): 点击次数，默认为 1
- `click_event` (ClickEvent|str): 点击事件类型，默认为左键单击

**返回**: `bool` - 操作是否成功

**示例**:
```python
from auto_engine_client.api.engine_proxy import click
from auto_engine_client.api.click_event_type import ClickEvent

# 左键单击
click(100, 200)

# 右键单击
click(100, 200, click_event=ClickEvent.RIGHT_CLICK)

# 双击
click(100, 200, times=2, click_event=ClickEvent.DOUBLE_CLICK)
```

#### `click_by_selector(selector: BySelector, times: int = 1, timeout: float = 5.0, click_event: (ClickEvent, str) = ClickEvent.CLICK) -> bool`

通过选择器定位元素并执行点击操作。

**参数**:
- `selector` (BySelector): 元素选择器
- `times` (int): 点击次数，默认为 1
- `timeout` (float): 查找元素的超时时间，默认 5.0 秒
- `click_event` (ClickEvent|str): 点击事件类型，默认为左键单击

**返回**: `bool` - 操作是否成功

**示例**:
```python
from auto_engine_client.api.engine_proxy import click_by_selector
from auto_engine_client.api.by import By

selector = By.text("登录")
click_by_selector(selector)

# 右键点击
click_by_selector(selector, click_event=ClickEvent.RIGHT_CLICK)

# 自定义超时时间
click_by_selector(selector, timeout=10.0)
```

---

### 触摸操作

#### `touch(x, y, times: int = 1) -> bool`

在指定坐标位置执行触摸操作。

**参数**:
- `x` (int/float): X 坐标
- `y` (int/float): Y 坐标
- `times` (int): 触摸次数，默认为 1

**返回**: `bool` - 操作是否成功

**示例**:
```python
from auto_engine_client.api.engine_proxy import touch

touch(100, 200)
touch(100, 200, times=2)  # 触摸两次
```

#### `touch_by_selector(selector: BySelector, times: int = 1, timeout: float = 5.0) -> bool`

通过选择器定位元素并执行触摸操作。

**参数**:
- `selector` (BySelector): 元素选择器
- `times` (int): 触摸次数，默认为 1
- `timeout` (float): 查找元素的超时时间，默认 5.0 秒

**返回**: `bool` - 操作是否成功

**示例**:
```python
from auto_engine_client.api.engine_proxy import touch_by_selector
from auto_engine_client.api.by import By

selector = By.text("确定")
touch_by_selector(selector)
```

---

### 悬停操作

#### `hover(x, y) -> bool`

在指定坐标位置执行悬停操作。

**参数**:
- `x` (int/float): X 坐标
- `y` (int/float): Y 坐标

**返回**: `bool` - 操作是否成功

**示例**:
```python
from auto_engine_client.api.engine_proxy import hover

hover(100, 200)
```

#### `hover_by_selector(selector: BySelector, timeout: float = 5.0) -> bool`

通过选择器定位元素并执行悬停操作。

**参数**:
- `selector` (BySelector): 元素选择器
- `timeout` (float): 查找元素的超时时间，默认 5.0 秒

**返回**: `bool` - 操作是否成功

**示例**:
```python
from auto_engine_client.api.engine_proxy import hover_by_selector
from auto_engine_client.api.by import By

selector = By.text("菜单")
hover_by_selector(selector)
```

---

### 滑动操作

#### `swipe(*args) -> bool`

在屏幕上从起始坐标滑动到结束坐标。

**参数**:
- 方式1: `swipe((start_x, start_y, end_x, end_y), steps)`
- 方式2: `swipe(start_x, start_y, end_x, end_y, steps)`

**返回**: `bool` - 操作是否成功

**示例**:
```python
from auto_engine_client.api.engine_proxy import swipe

# 方式1: 使用元组
swipe((100, 200, 300, 400), 10)

# 方式2: 直接传参
swipe(100, 200, 300, 400, 10)
```

#### `swipe_by_points(point_array, steps) -> bool`

通过点数组滑动。

**参数**:
- `point_array` (list): 滑动路径的点数组，格式为 `[{"x": x, "y": y}, ...]`
- `steps` (int): 滑动的步数

**返回**: `bool` - 操作是否成功

**示例**:
```python
from auto_engine_client.api.engine_proxy import swipe_by_points

points = [
    {"x": 100, "y": 200},
    {"x": 150, "y": 250},
    {"x": 200, "y": 300}
]
swipe_by_points(points, 10)
```

---

### 拖动操作

#### `drag(*args) -> bool`

在屏幕上从起始坐标拖动到结束坐标。

**参数**:
- 方式1: `drag((start_x, start_y, end_x, end_y), steps)`
- 方式2: `drag(start_x, start_y, end_x, end_y, steps)`

**返回**: `bool` - 操作是否成功

**示例**:
```python
from auto_engine_client.api.engine_proxy import drag

# 方式1: 使用元组
drag((100, 200, 300, 400), 10)

# 方式2: 直接传参
drag(100, 200, 300, 400, 10)
```

#### `drag_by_points(point_array, steps) -> bool`

通过点数组拖动。

**参数**:
- `point_array` (list): 拖动路径的点数组
- `steps` (int): 拖动的步数

**返回**: `bool` - 操作是否成功

**示例**:
```python
from auto_engine_client.api.engine_proxy import drag_by_points

points = [
    {"x": 100, "y": 200},
    {"x": 300, "y": 400}
]
drag_by_points(points, 10)
```

---

### 文本输入

#### `text(selector: BySelector, text: str, timeout: float = 5.0, is_clear: bool = True) -> bool`

在指定元素中输入文本。

**参数**:
- `selector` (BySelector): 输入框元素选择器
- `text` (str): 要输入的文本
- `timeout` (float): 查找元素的超时时间，默认 5.0 秒
- `is_clear` (bool): 是否先清空输入框（仅 Automator），默认 True

**返回**: `bool` - 操作是否成功

**示例**:
```python
from auto_engine_client.api.engine_proxy import text
from auto_engine_client.api.by import By

selector = By.text("用户名")
text(selector, "admin")

# 不清空直接输入
text(selector, "追加内容", is_clear=False)
```

#### `get_text(selector: BySelector, timeout: float = 5.0) -> str`

获取指定元素的文本内容。

**参数**:
- `selector` (BySelector): 元素选择器
- `timeout` (float): 查找元素的超时时间，默认 5.0 秒

**返回**: `str` - 元素的文本内容

**示例**:
```python
from auto_engine_client.api.engine_proxy import get_text
from auto_engine_client.api.by import By

selector = By.text("标题")
content = get_text(selector)
print(f"文本内容: {content}")
```

---

### 元素查找和等待

#### `exists(selector: BySelector, timeout: float = 5.0) -> bool`

检查指定元素是否存在。

**参数**:
- `selector` (BySelector): 元素选择器
- `timeout` (float): 查找元素的超时时间，默认 5.0 秒

**返回**: `bool` - 元素是否存在

**示例**:
```python
from auto_engine_client.api.engine_proxy import exists
from auto_engine_client.api.by import By

selector = By.text("登录按钮")
if exists(selector):
    print("元素存在")
else:
    print("元素不存在")
```

#### `wait(selector: BySelector, timeout: float = 5.0) -> bool`

等待指定元素出现。

**参数**:
- `selector` (BySelector): 元素选择器
- `timeout` (float): 等待的超时时间，默认 5.0 秒

**返回**: `bool` - 元素是否在超时时间内出现

**示例**:
```python
from auto_engine_client.api.engine_proxy import wait
from auto_engine_client.api.by import By

selector = By.text("加载完成")
if wait(selector, timeout=10.0):
    print("元素已出现")
else:
    print("元素未在超时时间内出现")
```

---

### 元素属性

#### `get_property(selector: BySelector, property_str: str, timeout: float = 5.0) -> str`

获取指定元素的属性值。

**参数**:
- `selector` (BySelector): 元素选择器
- `property_str` (str): 要获取的属性名称
- `timeout` (float): 查找元素的超时时间，默认 5.0 秒

**返回**: `str` - 属性值

**示例**:
```python
from auto_engine_client.api.engine_proxy import get_property
from auto_engine_client.api.by import By

selector = By.text("链接")
href = get_property(selector, "href")
print(f"链接地址: {href}")
```

---

### 元素树操作

#### `get_parents(selector: BySelector, timeout: float = 5.0)`

获取指定元素的所有父元素。

**参数**:
- `selector` (BySelector): 元素选择器
- `timeout` (float): 查找元素的超时时间，默认 5.0 秒

**返回**: 父元素列表

**示例**:
```python
from auto_engine_client.api.engine_proxy import get_parents
from auto_engine_client.api.by import By

selector = By.text("子元素")
parents = get_parents(selector)
```

#### `get_child(selector: BySelector, index: int, timeout: float = 5.0)`

获取指定元素的第 index 个子元素。

**参数**:
- `selector` (BySelector): 元素选择器
- `index` (int): 子元素的索引（从 0 开始）
- `timeout` (float): 查找元素的超时时间，默认 5.0 秒

**返回**: 子元素对象

**示例**:
```python
from auto_engine_client.api.engine_proxy import get_child
from auto_engine_client.api.by import By

selector = By.text("父元素")
first_child = get_child(selector, 0)
```

#### `get_children_count(selector: BySelector, timeout: float = 5.0) -> int`

获取指定元素的子元素数量。

**参数**:
- `selector` (BySelector): 元素选择器
- `timeout` (float): 查找元素的超时时间，默认 5.0 秒

**返回**: `int` - 子元素的数量

**示例**:
```python
from auto_engine_client.api.engine_proxy import get_children_count
from auto_engine_client.api.by import By

selector = By.text("列表")
count = get_children_count(selector)
print(f"子元素数量: {count}")
```

#### `get_selector_count(selector: BySelector, timeout: float = 5.0) -> int`

获取匹配选择器的元素数量。

**参数**:
- `selector` (BySelector): 元素选择器
- `timeout` (float): 查找元素的超时时间，默认 5.0 秒

**返回**: `int` - 匹配选择器的元素数量

**示例**:
```python
from auto_engine_client.api.engine_proxy import get_selector_count
from auto_engine_client.api.by import By

selector = By.text("按钮")
count = get_selector_count(selector)
print(f"匹配的元素数量: {count}")
```

---

### 系统操作

#### `home() -> None`

模拟按下设备的 Home 键。

**示例**:
```python
from auto_engine_client.api.engine_proxy import home

home()
```

#### `back() -> None`

模拟按下设备的返回键。

**示例**:
```python
from auto_engine_client.api.engine_proxy import back

back()
```

#### `recent() -> None`

模拟按下设备的最近任务键（显示最近使用的应用）。

**示例**:
```python
from auto_engine_client.api.engine_proxy import recent

recent()
```

---

### 应用和页面操作

#### `start_app(name: str, paramters: (list, str)) -> None`

启动指定包名的应用程序。

**参数**:
- `name` (str): 应用程序的包名或可执行文件名
- `paramters` (list|str): 启动参数

**示例**:
```python
from auto_engine_client.api.engine_proxy import start_app

# 启动应用
start_app("notepad.exe", "")

# 带参数启动
start_app("chrome.exe", "--new-window")
```

#### `open_url(url: str) -> None`

在浏览器中打开指定的 URL。

**参数**:
- `url` (str): 要打开的 URL

**示例**:
```python
from auto_engine_client.api.engine_proxy import open_url

open_url("https://www.example.com")
```

---

### 截图和转储

#### `snapshot(path: str = "") -> str`

截取当前屏幕的快照并保存到指定路径。

**参数**:
- `path` (str): 快照保存路径。如果为空，则使用默认路径

**返回**: `str` - 快照文件的路径

**示例**:
```python
from auto_engine_client.api.engine_proxy import snapshot

# 使用默认路径
snapshot_path = snapshot()

# 指定保存路径
snapshot_path = snapshot("./screenshots/screen.png")
```

#### `dump(path: str = "") -> str`

将当前页面的布局信息（如 UI 层次结构）转储到指定路径。

**参数**:
- `path` (str): 转储文件的保存路径。如果为空，则使用默认路径

**返回**: `str` - 转储文件的路径

**示例**:
```python
from auto_engine_client.api.engine_proxy import dump

# 使用默认路径
dump_path = dump()

# 指定保存路径
dump_path = dump("./dumps/page.xml")
```

#### `dump_tree()`

获取页面 UI 树结构。

**返回**: UI 树结构数据

**示例**:
```python
from auto_engine_client.api.engine_proxy import dump_tree

tree = dump_tree()
print(tree)
```

---

### 屏幕信息

#### `get_display_width() -> int`

获取设备屏幕的宽度（以像素为单位）。

**返回**: `int` - 设备屏幕的宽度

**示例**:
```python
from auto_engine_client.api.engine_proxy import get_display_width

width = get_display_width()
print(f"屏幕宽度: {width}px")
```

#### `get_display_height() -> int`

获取设备屏幕的高度（以像素为单位）。

**返回**: `int` - 设备屏幕的高度

**示例**:
```python
from auto_engine_client.api.engine_proxy import get_display_height

height = get_display_height()
print(f"屏幕高度: {height}px")
```

---

### 键盘输入

#### `send_keyboard(key_text: str)`

向当前焦点控件发送键盘输入。

**参数**:
- `key_text` (str): 要发送的文本内容或特殊键

**示例**:
```python
from auto_engine_client.api.engine_proxy import send_keyboard

# 发送普通文本
send_keyboard("Hello, World!")

# 发送特殊键（如果底层支持）
send_keyboard("{ENTER}")  # 回车键
send_keyboard("{TAB}")    # Tab 键
```

---

### 其他操作

#### `execute_shell_command(shell: str) -> bool`

在设备上执行指定的 shell 命令。

**参数**:
- `shell` (str): 要执行的 shell 命令

**返回**: `bool` - 命令是否成功执行

**示例**:
```python
from auto_engine_client.api.engine_proxy import execute_shell_command

execute_shell_command("echo Hello")
```

#### `find_selector_by_ocr(byText: str) -> str`

通过 OCR 技术查找包含指定文本的元素选择器。

**参数**:
- `byText` (str): 要查找的文本内容

**返回**: `str` - 选择器字符串

**示例**:
```python
from auto_engine_client.api.engine_proxy import find_selector_by_ocr

selector_str = find_selector_by_ocr("登录")
print(f"找到的选择器: {selector_str}")
```

---

## Web 特定 API

### Cookie 操作

#### `get_cookies()`

获取当前页面的所有 Cookie（仅 WebDriver）。

**返回**: Cookie 列表

**示例**:
```python
from auto_engine_client.api.web import get_cookies

cookies = get_cookies()
for cookie in cookies:
    print(f"{cookie['name']}: {cookie['value']}")
```

### HTTP 请求

#### `request(method: str, url: str, **kwargs) -> Dict[str, Any]`

发送 HTTP 请求（仅 WebDriver）。

**参数**:
- `method` (str): 请求方法，`'GET'`, `'POST'`, `'PUT'`, `'DELETE'`, `'PATCH'`
- `url` (str): 请求的 URL
- `**kwargs`: 其他请求参数（headers, data, json 等）

**返回**: `Dict[str, Any]` - 响应数据

**示例**:
```python
from auto_engine_client.api.web import request

# GET 请求
response = request('GET', 'https://api.example.com/data')

# POST 请求
response = request('POST', 'https://api.example.com/data', 
                   json={'key': 'value'},
                   headers={'Content-Type': 'application/json'})
```

---

## Windows 特定 API

### 窗口查找

#### `find_windows_by_keyword(keyword: str)`

查找标题包含指定关键字的所有窗口。

**参数**:
- `keyword` (str): 要匹配的关键字

**返回**: 包含窗口句柄和标题的列表

**示例**:
```python
from auto_engine_client.api.windows import find_windows_by_keyword

windows = find_windows_by_keyword("记事本")
for window in windows:
    print(f"窗口句柄: {window['handle']}, 标题: {window['title']}")
```

### 窗口操作

#### `maximize_window(window_title: str)`

将指定窗口最大化。

**参数**:
- `window_title` (str): 窗口的标题

**示例**:
```python
from auto_engine_client.api.windows import maximize_window

maximize_window("记事本")
```

#### `split_window_app_window(window_left_app: str, window_right_app: str)`

将两个应用窗口分屏显示。

**参数**:
- `window_left_app` (str): 左侧应用的窗口标题
- `window_right_app` (str): 右侧应用的窗口标题

**示例**:
```python
from auto_engine_client.api.windows import split_window_app_window

split_window_app_window("记事本", "计算器")
```

---

## 元素截图和文件上传

### 元素截图

#### `save_element_screenshot(selector: BySelector, save_path: str, timeout: float = 5.0) -> bool`

保存控件截图到指定路径。

**参数**:
- `selector` (BySelector): 元素选择器
- `save_path` (str): 截图保存的路径
- `timeout` (float): 查找元素的超时时间，默认 5.0 秒

**返回**: `bool` - 操作是否成功

**示例**:
```python
from auto_engine_client.api.engine_proxy import save_element_screenshot
from auto_engine_client.api.by import By

# WebDriver: 优先下载原图，失败则截图
selector = By.res('logo')
save_element_screenshot(selector, './logo.png')

# Automator: 截取控件区域
selector = By.desc('登录按钮')
save_element_screenshot(selector, './login_button.png')
```

### 文件上传

#### `upload_files(selector: BySelector, file_paths, timeout: float = 5.0) -> bool`

上传文件到指定的文件输入控件。

**参数**:
- `selector` (BySelector): 文件输入控件选择器
- `file_paths`: 文件路径，可以是单个字符串或文件路径列表
- `timeout` (float): 查找元素的超时时间，默认 5.0 秒

**返回**: `bool` - 操作是否成功

**引擎差异**:
- **WebDriver**: 支持单文件和多文件上传
- **Automator**: 只支持单文件上传，如果传入多个文件，只会使用第一个

**示例**:
```python
from auto_engine_client.api.engine_proxy import upload_files
from auto_engine_client.api.by import By

# WebDriver: 单文件上传
selector = By.id('file-upload')
upload_files(selector, '/path/to/file.png')

# WebDriver: 多文件上传
upload_files(selector, ['/path/to/file1.png', '/path/to/file2.jpg'])

# Automator: 单文件上传（RPA 方式）
selector = By.desc('选择文件')
upload_files(selector, 'C:\\Users\\user\\Documents\\file.png')
```

---

## 完整示例

### 示例1: Web 自动化

```python
from auto_engine_client.api.engine_proxy import (
    set_engine, open_url, click_by_selector, text, get_text, wait
)
from auto_engine_client.api.by import By

# 设置 WebDriver 引擎
set_engine('webdriver')

# 打开网页
open_url("https://www.example.com")

# 等待搜索框出现
search_box = By.xpath("//input[@id='search']")
wait(search_box, timeout=10.0)

# 输入搜索内容
text(search_box, "Python自动化")

# 点击搜索按钮
search_button = By.xpath("//button[@type='submit']")
click_by_selector(search_button)

# 等待结果加载
results = By.class_name("result-item")
wait(results, timeout=10.0)

# 获取第一个结果的文本
first_result = By.class_name("result-item").index(0)
result_text = get_text(first_result)
print(f"搜索结果: {result_text}")
```

### 示例2: 桌面应用自动化

```python
from auto_engine_client.api.engine_proxy import (
    set_engine, start_app, click_by_selector, text, snapshot
)
from auto_engine_client.api.by import By

# 设置 Automator 引擎
set_engine('automator')

# 启动记事本
start_app("notepad.exe", "")

# 等待窗口加载
window = By.clazz("Notepad")
wait(window, timeout=5.0)

# 点击编辑区域
edit_area = By.clazz("Edit")
click_by_selector(edit_area)

# 输入文本
text(edit_area, "Hello, Desktop Automation!")

# 截图保存
snapshot("./notepad_screenshot.png")
```

### 示例3: 复杂选择器使用

```python
from auto_engine_client.api.engine_proxy import click_by_selector, get_text
from auto_engine_client.api.by import By

# 组合多个条件
selector = (
    By.text("登录")
    .clazz("Button")
    .clickable(True)
    .enabled(True)
)

# 点击元素
click_by_selector(selector)

# 使用子元素查找
parent = By.text("商品列表")
child = By.text("购买")
selector = parent.has_child(child)
click_by_selector(selector)

# 使用深度控制
selector = By.text("菜单").depth(1, 3)
click_by_selector(selector)
```

---

## 注意事项

### 1. 引擎选择

- **WebDriver**: 适用于 Web 应用自动化，支持现代浏览器
- **Automator**: 适用于 Windows 桌面应用自动化，基于 UI Automation

### 2. 选择器优先级

建议按以下优先级使用选择器：
1. **ID/Resource ID** - 最稳定
2. **XPath** - 精确但可能随页面变化
3. **Class + Text 组合** - 平衡稳定性和灵活性
4. **Text** - 最简单但可能不稳定

### 3. 超时设置

- 默认超时时间为 5.0 秒
- 对于动态加载的元素，建议增加超时时间
- 使用 `wait()` 函数确保元素加载完成

### 4. 错误处理

```python
from auto_engine_client.api.engine_proxy import click_by_selector, exists
from auto_engine_client.api.by import By

selector = By.text("按钮")

# 检查元素是否存在再操作
if exists(selector, timeout=5.0):
    click_by_selector(selector)
else:
    print("元素未找到")
```

### 5. 性能优化

- 避免频繁切换引擎
- 复用选择器对象
- 合理设置超时时间
- 使用 `wait()` 而不是轮询检查

### 6. 平台差异

- **WebDriver**: 支持多文件上传、Cookie 操作、HTTP 请求
- **Automator**: 支持 Windows 窗口操作、RPA 文件上传
- 某些 API 可能在不同引擎下行为略有差异

---

## 常见问题

### Q: 如何判断当前使用的是哪个引擎？

```python
from auto_engine_client.api.engine_proxy import get_engine_type

engine = get_engine_type()
print(f"当前引擎: {engine}")
```

### Q: 元素定位失败怎么办？

1. 检查选择器是否正确
2. 增加超时时间
3. 使用 `wait()` 等待元素出现
4. 尝试使用其他定位方式（如 XPath）

### Q: 如何处理动态加载的元素？

```python
from auto_engine_client.api.engine_proxy import wait
from auto_engine_client.api.by import By

# 等待元素出现，设置较长的超时时间
selector = By.text("动态内容")
if wait(selector, timeout=30.0):
    # 元素已加载，执行操作
    click_by_selector(selector)
```

### Q: 文件上传失败怎么办？

- **WebDriver**: 确保文件路径正确，文件存在
- **Automator**: 确保文件对话框能正常打开，路径格式正确（Windows 路径）

---

## 更新日志

- **2026-01-26**: 初始版本，包含完整的 API 文档和示例

---

## 贡献指南

如有问题或建议，请联系开发团队。
