# -*- coding:utf-8 -*-
# Time:2/5/25 PM1:54
# Author:秋田
# FileName:uiautomation.py
# SoftWare:PyCharm
from typing import Tuple, Any

from engine_api.automator.click_event_type import ClickEvent
from engine_bridge.cloud_bridge.engine_api.by_selector import BySelector


def __get_selector():
    from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context
    if hasattr(cloud_rpa_context, 'engine_current_client') is False:
        raise ValueError('uiautomation engine value error')
    if hasattr(cloud_rpa_context, 'current_devices_id') is False:
        raise ValueError('uiautomation engine value error')
    if hasattr(cloud_rpa_context, 'engine_client') is False:
        raise ValueError('uiautomation engine value error')

    from engine_core.client_devices_manager import client_device_manager
    engine_context = client_device_manager.get_current_engine_context()
    if engine_context == None:
        raise ValueError('uiautomation engine value error')
    else:
        if hasattr(engine_context, 'engine_modules'):
            engine_modules = engine_context.engine_modules
            if hasattr(engine_modules, "uiautomation"):
                return engine_modules.uiautomation.uiautomator
            else:
                raise ValueError('uiautomation engine value error')
        else:
            raise ValueError('uiautomation engine value error')


def preload_engine(shell_cmd: str, args: str):
    return __get_selector().preload_engine(shell_cmd, args)


def click(pos: Tuple[int, int], times: int = 1, click_event: str = 'left_click') -> bool:
    """
    在指定坐标位置执行触摸操作。

    :param pos: (x,y)
    :param click_event:
    :param times: 触摸次数，默认为 1。
    :return: 操作是否成功。
    """
    if isinstance(click_event, ClickEvent):
        click_event = click_event.value
    return __get_selector().click(pos, times, click_event)


def click_by_selector(selector: BySelector, times: int = 1, timeout: float = 10.0
                      , click_event: str = 'left_click') -> bool:
    """
    在指定坐标位置执行触摸操作。

    :param selector:
    :param timeout:
    :param click_event:
    :param times: 触摸次数，默认为 1。
    :return: 操作是否成功。
    """
    if isinstance(click_event, ClickEvent):
        click_event = click_event.value
    return __get_selector().click_by_selector(selector, times, timeout, click_event)


def touch(pos: Tuple[int, int], times: int = 1) -> bool:
    """
    在指定坐标位置执行触摸操作。

    :param pos: 触摸位置的坐标 (x, y)。
    :param times: 触摸次数，默认为 1。
    :return: 操作是否成功。
    """
    return __get_selector().touch(pos, times)


def touch_by_selector(selector: BySelector, times: int = 1, timeout: float = 10.0) -> bool:
    """
    通过选择器定位元素并执行触摸操作。

    :param selector: 元素选择器。
    :param times: 触摸次数，默认为 1。
    :param timeout: 查找元素的超时时间，默认为 10.0 秒。
    :return: 操作是否成功。
    """
    return __get_selector().touch_by_selector(selector, times, timeout)


def hover(pos: Tuple[int, int]):
    """
    通过选择器定位元素并执行触摸操作。

    :param pos: 元素选择器。
    :param timeout: 查找元素的超时时间，默认为 10.0 秒。
    :return: 操作是否成功。
    """
    return __get_selector().hover(pos)


def hover_by_selector(selector: BySelector, timeout: float = 10.0):
    """
    通过选择器定位元素并执行触摸操作。

    :param selector: 元素选择器。
    :param timeout: 查找元素的超时时间，默认为 10.0 秒。
    :return: 操作是否成功。
    """
    return __get_selector().hover_by_selector(selector, timeout)


def swipe(pos: Tuple[int, int, int, int], steps: int) -> bool:
    """
    在屏幕上从起始坐标滑动到结束坐标。

    :param pos: 滑动路径的起始和结束坐标 (start_x, start_y, end_x, end_y)。
    :param steps: 滑动的步数。
    :return: 操作是否成功。
    """
    return __get_selector().swipe(pos, steps)


def swipe_by_points(point_array, steps) -> bool:
    """
    在屏幕上从起始坐标拖动到结束坐标。

    :param point_array: 拖动路径的点数组。
    :param steps: 拖动的步数。
    :return: 操作是否成功。
    """
    return __get_selector().swipe_by_points(point_array, steps)


def drag(pos: Tuple[int, int, int, int], steps: int) -> bool:
    """
    在屏幕上从起始坐标拖动到结束坐标。

    :param pos: 拖动路径的起始和结束坐标 (start_x, start_y, end_x, end_y)。
    :param steps: 拖动的步数。
    :return: 操作是否成功。
    """
    return __get_selector().drag(pos, steps)


def drag_by_points(point_array, steps) -> bool:
    """
    在屏幕上从起始坐标拖动到结束坐标。

    :param point_array: 拖动路径的点数组。
    :param steps: 拖动的步数。
    :return: 操作是否成功。
    """
    return __get_selector().drag_by_points(point_array, steps)


def text(selector: BySelector, text: str, timeout: float = 10.0) -> bool:
    """
    在指定元素中输入文本。

    :param selector: 元素选择器。
    :param text: 要输入的文本。
    :param timeout: 查找元素的超时时间，默认为 10.0 秒。
    :return: 操作是否成功。
    """
    return __get_selector().text(selector, text, timeout)


def get_text(selector: BySelector, timeout: float = 10.0) -> str:
    """
    获取指定元素的文本内容。

    :param selector: 元素选择器。
    :param timeout: 查找元素的超时时间，默认为 10.0 秒。
    :return: 文本内容。
    """
    return __get_selector().get_text(selector, timeout)


def get_property(selector: BySelector, property: str, timeout: float = 10.0) -> str:
    """
    获取指定元素的属性值。

    :param selector: 元素选择器。
    :param property: 要获取的属性名称。
    :param timeout: 查找元素的超时时间，默认为 10.0 秒。
    :return: 属性值。
    """
    return __get_selector().get_property(selector, property, timeout)


def exists(selector: BySelector, timeout: float = 10.0) -> bool:
    """
    检查指定元素是否存在。

    :param selector: 元素选择器。
    :param timeout: 查找元素的超时时间，默认为 10.0 秒。
    :return: 元素是否存在。
    """
    return __get_selector().exists(selector, timeout)


def wait(selector: BySelector, timeout: float = 10.0) -> bool:
    """
    等待指定元素出现。

    :param selector: 元素选择器。
    :param timeout: 等待的超时时间，默认为 10.0 秒。
    :return: 元素是否在超时时间内出现。
    """
    return __get_selector().wait(selector, timeout)


def get_parents(selector: BySelector, timeout: float = 10.0):
    """
    获取指定元素的所有父元素。

    :param selector: 元素选择器。
    :param timeout: 查找元素的超时时间，默认为 10.0 秒。
    :return: 父元素列表。
    """
    return __get_selector().get_parents(selector, timeout)


def get_child(selector: BySelector, index: int, timeout: float = 10.0):
    """
    获取指定元素的第 index 个子元素。

    :param selector: 元素选择器。
    :param index: 子元素的索引（从 0 开始）。
    :param timeout: 查找元素的超时时间，默认为 10.0 秒。
    :return: 子元素对象。
    """
    return __get_selector().get_child(selector, index, timeout)


def get_children_count(selector: BySelector, timeout: float = 10.0):
    """
    获取指定元素的子元素数量。

    :param selector: 元素选择器。
    :param timeout: 查找元素的超时时间，默认为 10.0 秒。
    :return: 子元素的数量。
    """
    return __get_selector().get_children_count(selector, timeout)


def get_selector_count(selector: BySelector, timeout: float = 10.0):
    """
    获取匹配选择器的元素数量。

    :param selector: 元素选择器。
    :param timeout: 查找元素的超时时间，默认为 10.0 秒。
    :return: 匹配选择器的元素数量。
    """
    return __get_selector().get_selector_count(selector, timeout)


def home() -> None:
    """
    模拟按下设备的 Home 键。

    :return: None
    """
    return __get_selector().home()


def back() -> None:
    """
    模拟按下设备的返回键。

    :return: None
    """
    return __get_selector().back()


def recent() -> None:
    """
    模拟按下设备的最近任务键（显示最近使用的应用）。

    :return: None
    """
    return __get_selector().recent()


def start_app(packageName: str, app_args: str) -> None:
    """
    启动指定包名的应用程序。

    :param packageName: 应用程序的包名。
    :return: None
    """
    return __get_selector().start_app(packageName, app_args)


def open_url(url: str) -> None:
    """
    在设备上打开指定的 URL。

    :param url: 要打开的 URL。
    :return: None
    """
    return __get_selector().open_url(url)


def switch_view(target: str, ext_params: Any = None) -> bool:
    """
    通知前端/引擎切换控制视图（control context）。

    约定的语义：
    - Android：切换 Activity
    - Web：切换 Tab
    - Win32：切换控制的应用/窗口

    参数：
    - target: 目标标识（如 activity 名 / tab 的某种标识 / 应用名等）
    - ext_params: 扩展参数（可选，作为 dict 或任意结构透传给底层实现）

    return:
    - 是否切换成功
    """
    if ext_params is None:
        ext_params = {}
    return __get_selector().switch_view(target, ext_params)


def close(target: str = "") -> bool:
    """
    关闭当前自动化目标。

    约定：
    - WebDriver: target 为空关闭浏览器；target 为 URL 时关闭对应 TAB；
    - Windows Automator: target 为空关闭前台应用；target 非空按应用/窗口名关闭；
    - Appium: target 为空关闭当前会话 app；target 非空按 appPackage 关闭。

    :param target: 关闭目标标识（URL / 应用名 / 包名），为空表示关闭当前默认目标。
    :return: 是否关闭成功。
    """
    return __get_selector().close(target)


def get_page() -> str:
    """
    获取当前控制页面句柄信息。

    约定：
    - WebDriver: 返回当前 URL；
    - Appium: 返回当前 Activity（栈顶）；
    - Windows/UIAutomator: 返回前台窗口标题。
    """
    return __get_selector().get_page()


def get_view_hierarchy() -> list[str]:
    """
    获取当前页面层级信息，并返回所有页面的 targetIds。

    说明：
    - 用于前端展示/切换控制上下文（Android/Web/Win32）。
    - 返回的是当前引擎侧“已注册/可切换”的页面标识列表（targetIDs）。
    """
    return __get_selector().get_view_hierarchy()

def snapshot(path: str = "") -> str:
    """
    截取当前屏幕的快照并保存到指定路径。

    :param path: 快照保存路径。如果为空，则使用默认路径。
    :return: 快照文件的路径。
    """
    return __get_selector().snapshot(path)


def get_snapshot_file_key() -> str:
    """
    获取快照文件的唯一标识（未实现）。

    :return: 空字符串。
    """
    return __get_selector().get_snapshot_file_key()


def get_screen_shot() -> str:
    """
    获取当前屏幕的截图（未实现）。

    :return: 空字符串。
    """
    return __get_selector().get_screen_shot()


def dump(path: str = "") -> str:
    """
    将当前页面的布局信息（如 UI 层次结构）转储到指定路径。

    :param path: 转储文件的保存路径。如果为空，则使用默认路径。
    :return: 转储文件的路径。
    """
    return __get_selector().dump(path)


def find_node_by_child_has_key(text: str = '') -> Any:
    """
    根据子节点的键值查找符合条件的节点。

    该方法会遍历当前页面的 UI 层次结构，并根据子节点中是否包含指定的键值（key）来定位目标节点。
    它通常用于自动化测试或 UI 操作场景中，帮助快速定位特定的 UI 元素。

    :param text: 子节点中需要匹配的键值（key）。如果为空字符串，则可能会返回所有符合条件的节点。
                 类型：str，默认值为空字符串。
    :return: 符合条件的节点对象，具体类型取决于底层实现（如 UI 框架或工具库）。
             如果未找到符合条件的节点，可能会返回 None 或空集合。
    """
    return __get_selector().find_node_by_child_has_key(text)


def find_node_by_key(text: str = '') -> Any:
    """
    根据节点的键值直接查找符合条件的节点。

    该方法会遍历当前页面的 UI 层次结构，并根据节点本身的键值（key）来定位目标节点。
    它通常用于自动化测试或 UI 操作场景中，帮助快速定位具有唯一标识符的 UI 元素。

    :param text: 节点中需要匹配的键值（key）。如果为空字符串，则可能会返回所有符合条件的节点。
                 类型：str，默认值为空字符串。
    :return: 符合条件的节点对象，具体类型取决于底层实现（如 UI 框架或工具库）。
             如果未找到符合条件的节点，可能会返回 None 或空集合。
    """
    return __get_selector().find_node_by_key(text)


def execute_shell_command(shell: str) -> bool:
    """
    在设备上执行指定的 shell 命令。

    :param shell: 要执行的 shell 命令。
    :return: 命令是否成功执行。
    """
    return __get_selector().execute_shell_command(shell)


def find_selector_by_ocr(byText: str) -> str:
    """
    通过 OCR 技术查找包含指定文本的元素选择器（未实现）。

    :param byText: 要查找的文本内容。
    :return: 空字符串。
    """
    return __get_selector().find_selector_by_ocr(byText)


def get_display_width() -> int:
    """
    获取设备屏幕的宽度（以像素为单位）。

    :return: 设备屏幕的宽度。
    """
    return __get_selector().get_display_width()


def get_display_height() -> int:
    """
    获取设备屏幕的高度（以像素为单位）。

    :return: 设备屏幕的高度。
    """
    return __get_selector().get_display_height()


def send_keyboard(key_text: str):
    """
        向当前焦点控件发送键盘输入。

        该函数通过调用 `engine_webdriver.send_keyboard()` 方法，将指定的文本发送到当前焦点的控件上。
        它可以用于模拟用户在输入框或其他可交互控件中输入文字的行为。

        参数:
            key_text (str): 要发送的文本内容。
                            - 文本可以包含普通字符（如字母、数字）或特殊键（如回车键、Tab 键等）。
                            - 如果需要发送特殊键，请确保底层实现支持这些键的解析和处理。

        返回值:
            返回 `engine_webdriver.send_keyboard()` 的执行结果。
            - 具体返回值取决于 `engine_webdriver.send_keyboard()` 的实现。
              例如，可能返回布尔值表示操作是否成功，或者返回 None 表示无返回值。

        示例:
            # 示例 1：发送普通文本
            send_keyboard("Hello, World!")

            # 示例 2：发送特殊键（假设底层支持）
            send_keyboard("{ENTER}")  # 模拟按下回车键

        注意事项:
            1. 确保在调用此函数之前，目标控件已经获得焦点。
               - 如果目标控件未聚焦，可能导致输入内容发送到错误的控件。
            2. 底层实现依赖于 `engine_webdriver.send_keyboard()`，请确保该方法已正确配置并支持所需的输入类型。
            3. 如果目标页面是动态加载的，可能需要等待页面元素加载完成后再调用此函数。
        """
    return __get_selector().send_keyboard(key_text)


def save_element_screenshot(selector: BySelector, save_path: str, timeout: float = 10.0) -> bool:
    """
    保存控件截图到指定路径。
    
    该函数优先尝试下载原图（如果是图片元素），以确保高清大图；如果无法获取原图，则使用截图方式截取控件。
    
    参数:
        selector (BySelector): 元素选择器，用于定位目标控件。
        save_path (str): 截图保存的路径。如果路径中的目录不存在，会自动创建。
        timeout (float): 查找元素的超时时间，默认为 10.0 秒。
    
    返回值:
        bool: 操作是否成功。成功返回 True，失败返回 False。
    
    示例:
        from engine_bridge.cloud_bridge.engine_api.by_selector import BySelector
        from engine_api.automator.uiautomation import save_element_screenshot
        
        # 通过 id 选择器保存截图
        selector = BySelector().res('logo')
        save_element_screenshot(selector, './logo.png')
        
        # 通过 xpath 选择器保存截图
        selector = BySelector().xpath('//img[@class="banner"]')
        save_element_screenshot(selector, './banner.png')
        
        # 使用自定义超时时间
        save_element_screenshot(selector, './element.png', timeout=15.0)
    
    注意事项:
        1. 对于图片元素（img标签），函数会尝试下载原图，这样可以获得更高质量的图片。
        2. 如果元素不是图片或无法下载原图，函数会自动切换到截图方式。
        3. 保存路径中的目录如果不存在，会自动创建。
        4. 如果元素未找到或定位失败，函数会返回 False 并记录错误日志。
    """
    return __get_selector().save_element_screenshot(selector, save_path, timeout)


def upload_files(selector: BySelector, file_paths: list, timeout: float = 10.0) -> bool:
    """
    上传文件到指定的文件输入控件。
    
    该函数根据当前使用的引擎类型自动选择上传方式：
    - WebDriver 引擎：支持单文件和多文件上传，优先使用 `set_input_files` 方法，失败则自动切换到 `filechooser` 方式。
    - Automator 引擎：使用 RPA 方式，只支持单文件上传（多文件只使用第一个），通过点击控件打开文件对话框，然后在地址栏输入文件路径。
    
    参数:
        selector (BySelector): 元素选择器，用于定位文件输入控件（通常是 input[type="file"] 或文件上传按钮）。
        file_paths: 文件路径，可以是单个文件路径字符串，或文件路径列表。
        timeout (float): 查找元素的超时时间，默认为 10.0 秒。
    
    返回值:
        bool: 操作是否成功。成功返回 True，失败返回 False。
    
    示例:
        from engine_bridge.cloud_bridge.engine_api.by_selector import BySelector
        from engine_api.automator.uiautomation import upload_files
        
        # WebDriver 引擎 - 单文件上传
        selector = BySelector().res('file-upload')
        upload_files(selector, '/path/to/file.png')
        
        # WebDriver 引擎 - 多文件上传
        selector = BySelector().xpath('//input[@type="file"]')
        upload_files(selector, ['/path/to/file1.png', '/path/to/file2.jpg'])
        
        # Automator 引擎 - 单文件上传（RPA 方式）
        selector = BySelector().desc('选择文件')
        upload_files(selector, 'C:\\Users\\user\\Documents\\file.png')
        
        # 使用自定义超时时间
        upload_files(selector, '/path/to/file.png', timeout=15.0)
    
    注意事项:
        1. 函数会自动验证文件是否存在，不存在的文件会导致上传失败。
        2. WebDriver 引擎支持单文件和多文件上传，传入字符串或列表都可以。
        3. Automator 引擎只支持单文件上传，如果传入多个文件，只会使用第一个文件，其他文件会被忽略。
        4. WebDriver 引擎会等待上传完成，包括上传进度指示器消失和成功提示出现。
        5. Automator 引擎使用 RPA 方式操作文件对话框，需要文件对话框能够正常打开。
        6. 如果元素未找到或定位失败，函数会返回 False 并记录错误日志。
    """
    return __get_selector().upload_files(selector, file_paths, timeout)
