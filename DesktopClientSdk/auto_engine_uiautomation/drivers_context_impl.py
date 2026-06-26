# -*- coding:utf-8 -*-
# Time:4/3/25 AM11:04
# Author:秋田
# FileName:drivers_context_impl.py
# SoftWare:PyCharm
import json
import re
import shlex
import subprocess
import threading
import time
import unicodedata
from typing import Dict
import os
import psutil
import win32gui
import win32con
import win32process
import auto_engine_client.drivers.automation_impl.uiautomation as uiauto
from auto_engine_client.cloud_engine_context import logger
from auto_engine_client.drivers.automation_impl.ms_app_manager import get_all_installed_apps
from auto_engine_client.drivers.automation_impl.uiautomation import PropertyId, AccessibleState, Control, EditControl, \
    ListControl, MouseEventFlag, SetCursorPos, GetScreenSize, Keys, DataItemControl, ComboBoxControl, DocumentControl, \
    CustomControl, MenuControl, MenuBarControl, MenuItemControl, SpecialKeyNames
from auto_engine_client.error.target_not_found_error import TargetNotFoundError

WHEEL_DELTA = 120  # 每格滚动单位


def escape_sendkeys(text: str) -> str:
    """
    将普通 { 和 } 转义为 {{} / {}},
    但保留 {SpecialKeyName} 形式的关键字不变。
    """
    # 预先把所有合法的 key 拿出来，省得每次循环查 dict
    allowed = set(SpecialKeyNames.keys())

    def _escape_custom_braces(input_str):
        # 使用正则表达式来查找 {任意字符串} 并替换为 {{}任意字符串{}}
        # 这里的 (.*?) 是一个非贪婪匹配，它会匹配尽可能少的字符
        return re.sub(r'\{(.*?)\}', r'{{}\1{}}', input_str)

    def _repl(m: re.Match[str]) -> str:
        inner = m.group(1)  # 去掉外层花括号后的内容
        result = m.group(0) if inner in allowed else m.group(0)
        return _escape_custom_braces(result)

    # 匹配最外层的花括号对
    return re.sub(r'\{([^}]*)\}', _repl, text)


def extract_list_headers(list_control):
    """
    提取 ListControl 的表头信息。
    :param list_control: ListControl 对象
    :return: 表头列的文本列表（以分号分隔）
    """
    headers = []

    # 查找 HeaderControl
    header_control = list_control.GetFirstChildControl()
    if not header_control:
        print("未找到表头控件 (HeaderControl)。")
        return ""

    # 遍历 HeaderControl 中的 HeaderItem 控件
    for header_item in header_control.GetChildren():
        if header_item.ControlTypeName == "HeaderItemControl":
            header_text = header_item.Name
            if header_text:
                headers.append(header_text)
                print(f"表头内容: {header_text}")

    return ";".join(headers) if headers else ""


def get_control_property(control, property_id):
    """
    获取控件的指定属性值。
    :param control: 控件对象
    :param property_id: 属性 ID
    :return: 属性值（如果为空则返回空字符串）
    """
    if isinstance(control, Control):
        try:
            property_value = control.GetPropertyValue(property_id)
            return property_value if property_value is not None else ""
        except Exception as e:
            print(f"获取属性失败: {e}")
            return ""
    return ""


def convert_accessibility_flags(status):
    """
    将 Accessibility 状态转换为布尔属性字典。
    :param status: Accessibility 状态位掩码
    :return: 包含布尔属性的字典
    """

    return {
        "@checkable": bool(status & (AccessibleState.Checked | AccessibleState.Mixed)),
        "@checked": bool(status & AccessibleState.Checked),
        "@enabled": not bool(status & AccessibleState.Unavailable),
        "@focusable": bool(status & AccessibleState.Focusable),
        "@focused": bool(status & AccessibleState.Focused),
        "@long-clickable": bool(status & AccessibleState.Pressed),
        "@editable": not bool(status & AccessibleState.ReadOnly),
    }


def generate_fast_hash(dictionary):
    """
    快速生成字典的哈希值。
    :param dictionary: 字典对象
    :return: 哈希值
    """
    items = tuple(sorted(dictionary.items()))
    return hash(items)


def is_control_clickable(control):
    rect = control.BoundingRectangle
    if rect.left == 0 and rect.top == 0 and rect.right == 0 and rect.bottom == 0:
        return False
    try:
        if control.GetPattern(uiauto.PatternId.InvokePattern) or control.GetPattern(uiauto.PatternId.TogglePattern):
            return True
    except Exception:
        pass
    return False


def serialize_control_to_dict(app_name, control, depth=0):
    """
    将控件序列化为字典格式。
    :param app_name: 应用程序名称
    :param control: 控件对象
    :param depth: 当前控件深度
    :return: 原始数据字典和精简数据字典
    """
    try:
        # 检查控件是否可见
        status = control.GetPropertyValue(PropertyId.LegacyIAccessibleStateProperty)
        visible = (AccessibleState.Invisible & status != AccessibleState.Invisible)
        if not visible or control is None:
            return None, None

        # 获取控件的基本属性
        rect = control.BoundingRectangle
        description = ""

        # 获取描述信息
        desc_value = get_control_property(control, PropertyId.LegacyIAccessibleDescriptionProperty)
        desc_helper = get_control_property(control, PropertyId.LegacyIAccessibleHelpProperty)

        if desc_helper:
            description = desc_helper
        if desc_value:
            description = desc_value
        # 如果是 ListControl，尝试提取表头信息
        if isinstance(control, ListControl):
            try:
                table_headers = extract_list_headers(control)
                if table_headers:
                    description = table_headers
            except BaseException as e:
                logger.error(e)

        is_click_able = is_control_clickable(control)
        # 构建精简字典并剔除空值
        compact_dict = {
            "@packageName": str(app_name) if app_name else None,
            "@Name": repr(control.Name) if control.Name else None,
            "@text": get_control_property(control, PropertyId.LegacyIAccessibleNameProperty),
            "@tag": control.ClassName if control.ClassName else None,
            "@content-desc": description if description else None,
            "@class": control.ControlTypeName if control.ControlTypeName else None,
            "@resource-id": control.AutomationId if control.AutomationId else None,
            "@bounds": f"[{rect.left},{rect.top}][{rect.right},{rect.bottom}]",
            "@Depth": depth,
            "@visible": visible,
            "@clickable": bool(is_click_able),

        }
        compact_dict = {k: v for k, v in compact_dict.items() if v is not None and v != ""}

        status_dict = convert_accessibility_flags(status)
        # 添加额外的状态信息和唯一标识符
        status_dict["@uuid"] = generate_fast_hash(compact_dict)

        # 构建完整字典，保留所有原始数据
        full_dict = {
            "@packageName": str(app_name),
            "@Name": repr(control.Name),
            "@text": get_control_property(control, PropertyId.LegacyIAccessibleNameProperty),
            "@tag": control.ClassName,
            "@content-desc": description,
            "@class": control.ControlTypeName,
            "@resource-id": control.AutomationId,
            "@bounds": f"[{rect.left},{rect.top}][{rect.right},{rect.bottom}]",
            "@Depth": depth,
            "@visible": visible,
            "@clickable": bool(is_click_able),
            "LegacyIAccessibleState": status,
            "control": control,
            "ControlType": control.ControlTypeName,
            "Handle": f"0x{control.NativeWindowHandle:X}({control.NativeWindowHandle})",
        }
        compact_dict.update(status_dict)
        full_dict.update(status_dict)
        return full_dict, compact_dict
    except Exception as e:
        print(f"序列化控件失败: {e}")
        return None, None


def serialize_child_controls(app_name, control, depth=0):
    """
    递归序列化控件及其子控件。
    :param app_name: 应用程序名称
    :param control: 控件对象
    :param depth: 当前控件深度
    :return: 完整数据列表和精简数据列表
    """
    full_data, compact_data = serialize_control_to_dict(app_name, control, depth)
    if full_data is None:
        return [], []

    full_children = [full_data]
    compact_children = []

    for child in control.GetChildren():
        child_full, child_compact = serialize_child_controls(app_name, child, depth + 1)
        full_children.extend(child_full)
        compact_children.append(child_compact)
    if len(compact_children) > 0:
        compact_data.update({"children": compact_children})
    return full_children, compact_data


def serialize_window_controls(app_name, root_control, depth=0):
    """
    序列化整个窗口的控件树。
    :param app_name: 应用程序名称
    :param root_control: 根控件对象
    :param depth: 当前控件深度
    :return: 完整数据列表和精简数据列表
    """
    full_data_list = []
    compact_data_list = []

    root__full, root_compact = serialize_control_to_dict(app_name, root_control, depth)

    for child in root_control.GetChildren():
        child_full, child_compact = serialize_control_to_dict(app_name, child, depth)
        if child_full:
            child_full_tree, child_compact_tree = serialize_child_controls(app_name, child, depth + 1)
            full_data_list.append([child_full, child_full_tree])
            if len(child_compact_tree) > 0:
                child_compact.update({"children": child_compact_tree})
            compact_data_list.extend([child_compact])
    if len(compact_data_list) > 0:
        root_compact.update({"children": compact_data_list})
    return full_data_list, root_compact


def CaptureControl(path):
    import os
    r = uiauto.GetRootControl()
    depth = 0
    name, ext = os.path.splitext(path)
    savePath = name + '_p' * depth + ext
    if r.CaptureToImage(savePath):
        logger.info('capture image: ' + savePath)
    return savePath


class UiAutoDumpService(threading.Thread):
    DEF_MAS_COAST_TIME = 3
    uiauto.TIME_OUT_SECOND = 3

    def __init__(self):
        threading.Thread.__init__(self)
        self.is_running = True
        self.dump_dict = {}
        self.dump_page_dict = {}
        self.current_app = ""
        self.read_time = time.time()
        self.is_dump_has_read = False
        uiauto.SetGlobalSearchTimeout(2)
        self.install_apps = get_all_installed_apps()

    def find_pane_control(self):
        try:
            forcesControls = uiauto.GetForegroundControl()
            if forcesControls.BoundingRectangle.width() * forcesControls.BoundingRectangle.height() != 0:
                app_name = re.sub(r'[\u200B\u200C\u200D\uFEFF]', '', forcesControls.Name)

                pane_control, dump_pane_control = serialize_window_controls(app_name, forcesControls)
                result = {forcesControls.Name: pane_control}
                dump_result = {forcesControls.Name: dump_pane_control}
                self.is_dump_has_read = True
                return result, dump_result
            start = time.time()
            controls = uiauto.GetRootControl().GetChildren()
            print('GetChild coast time' + str(time.time() - start))
            result = {}
            dump_result = {}
            for control in controls:
                app_name = re.sub(r'[\u200B\u200C\u200D\uFEFF]', '', control.Name)
                if control.BoundingRectangle.width() * control.BoundingRectangle.height() != 0:
                    pane_control, dump_pane_control = serialize_window_controls(app_name, control)
                    self.is_dump_has_read = True
                    dump_result.update({control.Name: dump_pane_control})
                    result.update({control.Name: pane_control})
            return result, dump_result
        except Exception as e:
            print(f"Error in find_pane_control: {e}")
            return {}, {}

    def run(self) -> None:
        try:
            self.is_running = True
            print(f"run thread")
            with uiauto.UIAutomationInitializerInThread():
                while self.is_running:
                    self.read_time = time.time()
                    self.dump_dict, self.dump_page_dict = self.__dumps()
                    time.sleep(1)
        except Exception as e:
            print(f"Error in run: {e}")

    def __dumps(self):
        try:
            dumps, dump_page = self.find_pane_control()
            return dumps, dump_page
        except Exception as e:
            print(f"Error in __dumps: {e}")
            return {}

    def read_ui_dumps(self):
        try:
            if len(self.dump_dict) == 0 or not self.is_dump_has_read:
                return self.__dumps()
            if time.time() - self.read_time > self.DEF_MAS_COAST_TIME:
                return self.__dumps()
            return self.dump_dict
        except Exception as e:
            print(f"Error in read_ui_dumps: {e}")
            return {}

    def stop(self):
        self.is_running = False

    def _find_elements_by_id(self, controls=None, id=None):
        if controls is None:
            controls = self.dump_dict
        if not isinstance(controls, (dict, list)):
            return []
        result = []
        if isinstance(controls, dict):
            controls_items = controls.values()
        else:
            controls_items = controls
        for control in controls_items:
            if isinstance(control, dict):
                if id == control.get('@resource-id'):
                    result.append(control)
            elif isinstance(control, (dict, list)):
                temp = self._find_elements_by_id(control, id)
                result.extend(temp)
        return result

    def find_elements_by_id(self, id=None):
        controls = self.dump_dict
        return self._find_elements_by_id(controls, id)

    def _find_elements_by_text(self, controls=None, text=None):
        if controls is None:
            controls = self.dump_dict
        if not isinstance(controls, (dict, list)) or not text:
            return []
        result = []
        try:
            pattern = re.compile(text)
        except re.error:
            pattern = None
        if isinstance(controls, dict):
            controls_items = controls.values()
        else:
            controls_items = controls
        for control in controls_items:
            if isinstance(control, dict):
                if control.get('@visible'):
                    name = control.get('@Name', '')
                    legacy_name = control.get('@text', '')
                    if (pattern and (pattern.search(name) or pattern.search(legacy_name))) or (
                            text == name or text == legacy_name):
                        result.append(control)
            elif isinstance(control, (dict, list)):
                temp = self._find_elements_by_text(control, text)
                result.extend(temp)
        return self.__filter_result(result, text)

    def find_elements_by_text(self, text=None):
        controls = self.dump_dict
        return self._find_elements_by_text(controls, text)

    def _find_elements_by_desc(self, controls=None, desc=None):
        if controls is None:
            controls = self.dump_dict
        if not isinstance(controls, (dict, list)) or not desc:
            return []
        result = []
        try:
            pattern = re.compile(desc)
        except re.error:
            pattern = None
        if isinstance(controls, dict):
            controls_items = controls.values()
        else:
            controls_items = controls
        for control in controls_items:
            if isinstance(control, dict):
                if control.get('@visible'):
                    content_desc = control.get('@content-desc', '')
                    if (pattern and pattern.search(content_desc)) or (desc == content_desc):
                        result.append(control)
            elif isinstance(control, (dict, list)):
                temp = self._find_elements_by_desc(control, desc)
                result.extend(temp)
        return self.__filter_result(result, desc)

    def find_elements_by_tag(self, desc=None):
        controls = self.dump_dict
        return self._find_elements_by_tag(controls, desc)

    def _find_elements_by_tag(self, controls=None, tag=None):
        if controls is None:
            controls = self.dump_dict
        if not isinstance(controls, (dict, list)) or not tag:
            return []
        result = []
        try:
            pattern = re.compile(tag)
        except re.error:
            pattern = None
        if isinstance(controls, dict):
            controls_items = controls.values()
        else:
            controls_items = controls
        for control in controls_items:
            if isinstance(control, dict):
                if control.get('@visible'):
                    content_tag = control.get('@tag', '')
                    if (pattern and pattern.search(content_tag)) or (tag == content_tag):
                        result.append(control)
            elif isinstance(control, (dict, list)):
                temp = self._find_elements_by_tag(control, tag)
                result.extend(temp)
        return self.__filter_result(result, tag)

    def find_elements_by_desc(self, desc=None):
        controls = self.dump_dict
        return self._find_elements_by_desc(controls, desc)

    def _find_elements_by_xpath(self, controls=None, xpath=None):
        if controls is None:
            controls = self.dump_dict
        if not isinstance(controls, (dict, list)):
            return []
        print('un support xpath search in ui automation')
        return []

    def find_elements_by_xpath(self, xpath=None):
        controls = self.dump_dict
        return self._find_elements_by_xpath(controls, xpath)

    def _find_elements_by_class_name(self, controls=None, name=None):
        if controls is None:
            controls = self.dump_dict
        if not isinstance(controls, (dict, list)):
            return []
        result = []
        if isinstance(controls, dict):
            controls_items = controls.values()
        else:
            controls_items = controls
        for control in controls_items:
            if isinstance(control, dict):
                class_name = control.get('@class', '')
                control_type = control.get('ControlType', '')
                if name and (name in class_name or name in control_type):
                    result.append(control)
            elif isinstance(control, (dict, list)):
                temp = self._find_elements_by_class_name(control, name)
                result.extend(temp)
        return result

    def find_elements_by_class_name(self, name=None):
        controls = self.dump_dict
        return self._find_elements_by_class_name(controls, name)

    @staticmethod
    def __filter_result(result, text=None):
        match_result = []
        temp_result = []
        for item in result:
            name = item.get('@Name', '')
            legacy_name = item.get('@text', '')
            value = item.get('@content-desc', '')
            if name == text or text == legacy_name or text == value:
                match_result.append(item)
            else:
                temp_result.append(item)
        match_result.extend(temp_result)
        return match_result

    def main(self):
        try:
            if not automator_context_service.is_alive():
                automator_context_service.start()
            else:
                print('线程已经启动')
        except Exception as e:
            print(f"Error: 无法启动线程 {e}")
        return automator_context_service

    def get_parents(self, app_name, objects):
        if isinstance(objects, dict):
            obj = objects.get('control', None)
        else:
            return None
        if obj is not None:
            if isinstance(obj, Control):
                obj, dump_obj = serialize_control_to_dict(app_name=app_name, control=obj.GetParentControl())
                return obj
        return None

    def get_app_pages(self):
        controls = uiauto.GetRootControl().GetChildren()
        return controls

    def get_focused_control(self):
        return uiauto.GetForegroundControl()

    def refresh_page(self):
        """刷新当前页面引用"""
        uiauto.SendKey(Keys.VK_F5)

    def get_viewport_rect(self) -> Dict:
        """获取当前可视区域在全局页面中的位置"""
        pass

    def _smooth_scroll_to_y_position(self, target_y: int):
        """平滑滑动到页面的某个 Y 坐标位置"""
        pass

    def mouse_click(self, x: int, y: int):
        """模拟鼠标点击指定坐标"""
        uiauto.Click(x, y)
        return True

    def mouse_move(self, x: int, y: int):
        """模拟鼠标点击指定坐标"""
        uiauto.MoveTo(x, y)
        return True

    def keyboard_input(self, text: str):
        """模拟键盘输入文本"""
        uiauto.SendKeys(text)
        return True

    def drag_location(self, start_x: int, start_y: int, end_x: int, end_y: int, steps: int):
        """
        模拟鼠标拖拽操作。
        :param start_x: 起点的 x 坐标
        :param start_y: 起点的 y 坐标
        :param end_x: 终点的 x 坐标
        :param end_y: 终点的 y 坐标
        :param steps: 拖拽的步数（每一步的像素距离）
        """
        try:
            # 设置起始位置
            SetCursorPos(start_x, start_y)
            time.sleep(0.05)  # 等待鼠标位置稳定

            # 按下鼠标左键
            uiauto.DragDrop(start_x, start_y, end_x, end_y, 1)

        except Exception as e:
            print(f"Error during drag_location: {e}")

    def drag_array(self, point_array: list, steps: int):
        """
        根据坐标点列表模拟精确拖拽。
        :param point_array: 坐标点列表，例如 [(x1, y1), (x2, y2), ...]
        :param steps: 每段拖拽的步数
        """
        if not isinstance(point_array, list) or len(point_array) < 2:
            raise ValueError("point_array must be a list with at least two points.")

        # 遍历坐标点列表，依次拖拽
        for i in range(len(point_array) - 1):
            start_point = point_array[i]
            end_point = point_array[i + 1]

            # 确保每个点是有效的 (x, y) 坐标
            if not (isinstance(start_point, (tuple, list)) and len(start_point) == 2):
                raise ValueError(f"Invalid start point at index {i}: {start_point}")
            if not (isinstance(end_point, (tuple, list)) and len(end_point) == 2):
                raise ValueError(f"Invalid end point at index {i + 1}: {end_point}")

            # 提取坐标
            start_x, start_y = start_point
            end_x, end_y = end_point

            # 调用 drag_location 完成该段拖拽
            self.drag_location(start_x, start_y, end_x, end_y, steps)

            # 添加小的时间间隔，模拟真实拖拽
            time.sleep(0.1)

    def dump(self) -> Dict:
        """生成页面所有 iframe 的 DOM 树结构"""
        return self.dump_page_dict

    def dump_with_context(self, frame, parent_offset: Dict = None) -> Dict:
        """构建指定 frame 的 DOM 树结构"""
        pass

    def get_scroll_offsets(self) -> Dict:
        """获取当前滚动偏移量"""
        pass

    def swipe_local_array(self, point_array: list, steps: int):
        """
        根据坐标点列表模拟滑动。
        :param point_array: 坐标点列表，例如 [(x1, y1), (x2, y2), ...]
        :param steps: 每段滑动的步数
        """
        if not isinstance(point_array, list) or len(point_array) < 2:
            raise ValueError("point_array must be a list with at least two points.")

        # 遍历坐标点列表，依次滑动
        for i in range(len(point_array) - 1):
            start_point = point_array[i]
            end_point = point_array[i + 1]

            # 确保每个点是有效的 (x, y) 坐标
            if not (isinstance(start_point, (tuple, list)) and len(start_point) == 2):
                raise ValueError(f"Invalid start point at index {i}: {start_point}")
            if not (isinstance(end_point, (tuple, list)) and len(end_point) == 2):
                raise ValueError(f"Invalid end point at index {i + 1}: {end_point}")

            # 提取坐标
            start_x, start_y = start_point
            end_x, end_y = end_point

            # 调用 swipe_location 完成该段滑动
            self.swipe_location(start_x, start_y, end_x, end_y, steps)

            # 添加小的时间间隔，模拟真实滑动
            time.sleep(0.1)
        return True

    def swipe_location(self, start_x: int, start_y: int, end_x: int, end_y: int, steps: int):
        """
        使用鼠标滚轮模拟滑动操作。
        :param start_x: 起点的 x 坐标
        :param start_y: 起点的 y 坐标
        :param end_x: 终点的 x 坐标
        :param end_y: 终点的 y 坐标
        :param steps: 滑动的步数（每一步的像素距离）
        """
        # 计算总距离
        total_delta_x = end_x - start_x
        total_delta_y = end_y - start_y

        # 每一步的增量
        step_delta_x = total_delta_x / steps
        step_delta_y = total_delta_y / steps

        # 当前鼠标位置
        current_x, current_y = start_x, start_y
        SetCursorPos(int(current_x), int(current_y))

        # 模拟滑动
        for i in range(steps):
            # 更新当前坐标
            current_x += step_delta_x
            current_y += step_delta_y

            # 计算需要滚动的格数（以 120 为单位）
            delta_x = round(current_x - (current_x if i == 0 else round(current_x - step_delta_x)))
            delta_y = round(current_y - (current_y if i == 0 else round(current_y - step_delta_y)))

            # 将像素距离转换为滚轮单位（120 为一格）
            # wheel_steps_x = max(1, delta_x // WHEEL_DELTA) if delta_x > 0 else min(-1, delta_x // WHEEL_DELTA)
            # wheel_steps_y = max(1, delta_y // WHEEL_DELTA) if delta_y > 0 else min(-1, delta_y // WHEEL_DELTA)

            # 调用 Win32 API 模拟鼠标滚轮事件
            if delta_x != 0:
                uiauto.mouse_event(MouseEventFlag.Wheel, 0, 0, int(delta_x), 0)
            if delta_y != 0:
                uiauto.mouse_event(MouseEventFlag.Wheel, 0, 0, int(delta_y), 0)

            # 添加小的时间间隔，模拟真实滑动
            time.sleep(0.01)

        # 确保最终位置精确到达终点
        final_x, final_y = round(end_x), round(end_y)
        if round(current_x) != final_x or round(current_y) != final_y:
            SetCursorPos(final_x, final_y)
        return True

    def is_single_char(self, char):
        return len(char) == 1

    def send_keyboard(self, key: str):
        """发送键盘按键事件"""
        send_keys = escape_sendkeys(key)
        try:
            uiauto.SendKeys(send_keys)
        except Exception as e:
            print(f"Error sending character '{key}': {e}")
        return True

    def goto(self, url: str):
        """导航到指定 URL"""
        params = []
        params.append(url)

        return self.start_app('Microsoft Edge', "".join(params))

    def screenshot(self, path: str, full_page: bool = False):
        """截取页面截图"""
        return CaptureControl(path)

    def is_focus_on_input(self, page) -> bool:
        """检查当前焦点是否在输入控件"""
        """
        检查当前焦点是否在输入控件上。
        :param page: 当前页面对象（可选，用于上下文信息）
        :return: 如果焦点在输入控件上，返回 True；否则返回 False
        """
        try:
            # 获取当前焦点控件
            focused_control = uiauto.GetFocusedControl()

            # 打印调试信息（可选）
            if focused_control:
                logger.info(f"Focused Control: {focused_control.Name}, Type: {focused_control.ControlType}")

            # 判断控件类型是否为输入控件
            if focused_control and focused_control.ControlType in [
                uiauto.ControlType.EditControl,  # 单行或多行文本框
                uiauto.ControlType.ComboBoxControl,  # 下拉框
                uiauto.ControlType.DocumentControl  # 富文本编辑器
            ]:
                return True
            return False
        except Exception as e:
            logger.error(f"Error while checking focus on input: {e}")
            return False

    def get_child(self, app_name, obj, index=0):
        if isinstance(obj, dict):
            obj = obj.get('control', None)
        if obj is not None:
            if isinstance(obj, Control):
                control = obj.GetChildren()[index]
                child_obj, child_dump_obj = serialize_control_to_dict(app_name=app_name, control=control, depth=0)
                return child_obj
            return None
        return None

    def is_process_running(self, process_name):
        """
        检查指定的进程是否正在运行。

        :param process_name: 进程名称（如 notepad.exe）
        :return: 如果进程正在运行，返回 True；否则返回 False
        """
        for proc in psutil.process_iter(['pid', 'name']):
            if proc.info['name'] == process_name:
                return True
        return False

    def kill_process_by_name(self, process_name):
        """
        根据进程名称终止进程。

        :param process_name: 进程名称（如 notepad.exe）
        """
        for proc in psutil.process_iter(['pid', 'name']):
            if proc.info['name'] == process_name:
                try:
                    proc.kill()
                    print(f"已终止进程: {process_name}")
                except Exception as e:
                    print(f"终止进程失败: {e}")

    def close_window_by_title(self, window_title):
        """
        根据窗口标题关闭窗口。

        :param window_title: 窗口标题
        """

        def enum_windows_callback(hwnd, _):
            if win32gui.IsWindowVisible(hwnd):
                title = win32gui.GetWindowText(hwnd)
                if window_title in title:
                    win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
                    print(f"已关闭窗口: {title}")

        win32gui.EnumWindows(enum_windows_callback, None)

    def __start_app(self, apps, packageName, args):
        for app in apps:
            try:
                app_name = app.get('Name', '')
                exe_path = app.get('ExePath', '')
                if app_name is None:
                    app_name = ''
                if exe_path is None:
                    exe_path = ''
                if packageName in app_name or packageName in exe_path:
                    self.current_app = app_name
                    start_command = app["StartCommand"]

                    # 检查应用是否已启动
                    if self.is_process_running(start_command):
                        print(f"检测到应用已启动: {start_command}")

                        # 尝试关闭窗口
                        self.close_window_by_title(app_name)

                        # 如果窗口未关闭，强制终止进程
                        if self.is_process_running(start_command):
                            self.kill_process_by_name(start_command)

                    # 拼装完整的启动命令
                    if isinstance(args, list):
                        start_cmd = f'"{start_command}" {" ".join(args)}'
                    else:
                        start_cmd = f'"{start_command}" {args}'

                    # 使用 os.system 启动应用
                    try:
                        print(f"执行命令: {start_cmd}")
                        os.system(start_cmd)
                        return True
                    except Exception as e:
                        print(f"启动失败: {e}")
                        return False
            except BaseException as e:
                print(e)
                return False

    def start_app(self, packageName, args):
        """
        启动应用程序并传递命令行参数。
        如果应用已启动，则先关闭窗口并重新启动。
        """
        apps = self.install_apps
        if self.__start_app(apps, packageName, args):
            return True
        else:
            self.install_apps = get_all_installed_apps()
            apps = self.install_apps
            return self.__start_app(apps, packageName, args)

    def text(self, objects, text, is_clear):
        control = None
        obj = None
        if isinstance(objects, list):
            for index in range(0, len(objects)):
                temp = objects[index]
                if temp.__contains__('control'):
                    if isinstance(temp['control'],
                                  (EditControl, DataItemControl, CustomControl, DocumentControl, ComboBoxControl)):
                        obj = temp
                        break
            if obj is not None:
                control = obj['control']
            if isinstance(control, Control):
                uiauto.Click(control.BoundingRectangle.xcenter(), control.BoundingRectangle.ycenter())
        elif isinstance(objects, dict):
            if objects.__contains__('control'):
                control = objects['control']
                if isinstance(control, Control):
                    control.Click()
                    uiauto.Click(control.BoundingRectangle.xcenter(), control.BoundingRectangle.ycenter())
        else:
            return False
        if control:
            if is_clear:
                uiauto.SendKeys('{Ctrl}a{Delete}')
            uiauto.SendKeys(text)
            return True
        else:
            return False

    def get_bounds_rect(self, selector):
        bounds = selector.get('@bounds')
        if isinstance(bounds, str):
            bounds_temp = list(map(int, re.findall(r'\d+', bounds)))
            # 解析为左上角(x1,y1)和右下角(x2,y2)
            x1, y1, x2, y2 = bounds_temp
            return {
                'left': int(x1),
                'top': int(y1),
                'right': int(x2),
                'bottom': int(y2)
            }
        return None

    def touch(self, obj: dict):
        if obj.__contains__('control'):
            control = obj['control']
            touch_able = obj['@clickable']
            if touch_able:
                if isinstance(control, (MenuControl, MenuBarControl, MenuItemControl)):
                    rect = self.get_bounds_rect(obj)
                    if rect:
                        uiauto.Click(int((rect.get('left') + rect.get('right')) / 2),
                                     int((rect.get('top') + rect.get('bottom')) / 2))
                        return True
                elif isinstance(control, Control):
                    control.Click()
                    return True
            else:
                rect = self.get_bounds_rect(obj)
                if rect:
                    uiauto.Click(int((rect.get('left') + rect.get('right')) / 2),
                                 int((rect.get('top') + rect.get('bottom')) / 2))
                    return True
        return False

    def get_display_width(self) -> int:
        screenWidth, screenHeight = GetScreenSize()
        screen_size = screenWidth
        return screen_size

    def _get_display_height(self) -> int:
        screenWidth, screenHeight = GetScreenSize()
        screen_size = screenHeight
        return screen_size

    def get_children_count(self, objects):
        if isinstance(objects, dict):
            obj = objects.get('control', None)
        else:
            return 0
        if obj is not None and isinstance(obj, Control):
            return len(obj.GetChildren())
        return 0

    def is_exists(self, selector, timeout):
        start_time = int(time.time())
        count = 0
        target = selector['control']
        if not isinstance(target, Control):
            raise ValueError("参数异常")
        if target.Exists(timeout):
            return True
        else:
            raise TargetNotFoundError("target %s is not found")

    def mouse_right_click(self, x, y):
        uiauto.RightClick(x, y)
        return True

    def mouse_middle_click(self, x, y):
        uiauto.MiddleClick(x, y)
        return True

    def mouse_double_click(self, x, y):
        uiauto.SetCursorPos(x, y)
        uiauto.mouse_event(MouseEventFlag.LeftDown, 0, 0, 0, 0)
        uiauto.mouse_event(MouseEventFlag.LeftDown, 0, 0, 0, 0)
        return True

    def touch_right_click(self, obj):
        if obj.__contains__('control'):
            control = obj['control']
            touch_able = obj['@clickable']
            if touch_able:
                if isinstance(control, Control):
                    control.RightClick()
                    return True
            else:
                rect = self.get_bounds_rect(obj)
                if rect:
                    uiauto.RightClick(int((rect.get('left') + rect.get('right')) / 2),
                                      int((rect.get('top') + rect.get('bottom')) / 2))
                    return True
        return False

    def touch_middle_click(self, obj):
        if obj.__contains__('control'):
            control = obj['control']
            if isinstance(control, Control):
                control.MiddleClick()
                return True
        return False

    def touch_double_click(self, obj):
        if obj.__contains__('control'):
            control = obj['control']
            if isinstance(control, Control):
                control.DoubleClick()
                return True
        return False

    def preload_win_automator(self, shell_cmd, args: (str, dict)):
        """
            执行Shell命令并返回标准化结果
            :param shell_cmd: 基础命令（如"python script.py"）
            :param args: 参数，支持字符串或字典格式（字典自动转换为CLI参数）
            :return: 包含状态码、输出、错误信息的字典
            """
        # 参数解析与安全拼接
        arg_str = ""
        if isinstance(args, dict):
            for key, value in args.items():
                if isinstance(value, bool) and value:  # 布尔类型仅True时添加标识[2]
                    arg_str += f" --{key}"
                elif not isinstance(value, bool):
                    arg_str += f" --{key} {shlex.quote(str(value))}"  # 防止命令注入[3][8]
        elif isinstance(args, str):
            arg_str = f" {args.strip()}"

        full_cmd = f"{shell_cmd.strip()}{arg_str}"
        # 执行命令并捕获结果
        try:
            result = subprocess.run(
                full_cmd,
                shell=True,  # 支持管道和复杂命令[2][3]
                check=True,  # 非零状态码触发异常[2]
                text=True,  # 返回字符串而非字节流[2]
                capture_output=True,  # 同时捕获stdout/stderr[2]
                timeout=30,  # 默认30秒超时
                universal_newlines=True  # 统一换行符处理[3]
            )
            return {
                "status": "success",
                "code": result.returncode,
                "output": result.stdout.strip(),
                "error": result.stderr.strip()
            }
        except subprocess.CalledProcessError as e:
            return {
                "status": "error",
                "code": e.returncode,
                "output": e.stdout.strip(),
                "error": e.stderr.strip()
            }
        except subprocess.TimeoutExpired as e:
            return {
                "status": "timeout",
                "code": -1,
                "error": str(e)
            }


automator_context_service = UiAutoDumpService()

if __name__ == '__main__':
    import os

    os.system(
        'start msedge /incognito ' + 'https://www.taobao.com')
    automator_context_service = automator_context_service.main()
    for index in range(0, 100):
        # print(automator_context_service.read_ui_dumps())
        selectors = automator_context_service.find_elements_by_text("免费注册")
        print(selectors)
        if len(selectors) > 0:
            json_object = json.dumps(automator_context_service.dump(), ensure_ascii=False)
            control = selectors[0]['control']
            if isinstance(control, Control):
                control.Click()
                break
        time.sleep(1)

    for index in range(0, 100):
        selectors = automator_context_service.find_elements_by_desc("请输入你的手机号码")
        print(selectors)
        if len(selectors) > 0:
            control = selectors[0]['control']
            if isinstance(control, EditControl):
                control.Click()
                control.SendKeys('{Ctrl}a{Delete}')
                control.SendKeys("123344112123")
                control.SendKeys('{Ctrl}a{Delete}')
                control.SendKeys("444229292929")
                break
        time.sleep(1)

    for index in range(0, 100):
        selectors = automator_context_service.find_elements_by_text("输入校验码")
        print(selectors)
        if len(selectors) > 0:
            control = selectors[0]['control']
            if isinstance(control, EditControl):
                control.Click()
                control.SendKeys('{Ctrl}a{Delete}')
                control.SendKeys("1231")

                control.SendKeys('{Ctrl}a{Delete}')
                control.SendKeys("4567")
                break
        time.sleep(1)
