# -*- coding:utf-8 -*-
"""
GameEntryRemoteObject — @called_remote_function 远程对象

远程调用示例 (Client 端):
  class MyGameEntry(RemoteObject):
      def __init__(self):
          self.cls_name = 'GameEntryRemoteObject'
          self.package_name = 'rpa_service_app.game_hall.game_entry_remote_object'
          super().__init__(self.package_name, self.cls_name)

      @called_remote_function
      def enter_game_hall(self, device_id, match_id): return

  obj = MyGameEntry()
  obj.enter_game_hall('device_001', 'match_a3f9b21c')
  # 或不传 match_id
  obj.enter_game_hall('device_001', '')
"""
import json


class GameEntryRemoteObject:
    """棋牌游戏大厅入口远程业务对象

    __init__ 签名兼容 RemoteObject:
      GameEntryRemoteObject(package_name, cls_name, is_new_obj, init_func)
    """

    def __init__(self, package_name: str = '', cls_name: str = '', is_new_obj: bool = True, init_func: str = ''):
        self._package_name = package_name
        self._cls_name = cls_name

    def enter_game_hall(self, device_id: str = '', match_id: str = '') -> str:
        """启动手机 app 并进入棋牌游戏对局

        Args:
            device_id: 设备 ID，用于截图按设备分目录
            match_id: 对局 ID（可选），体现在截图文件名中
        """
        from rpa_service_app.game_hall.game_entry_module import enter_game_hall
        return enter_game_hall(device_id, match_id)

    def close_game_app(self, device_id: str = '', match_id: str = '') -> str:
        """关闭棋牌游戏应用（package_name 从 rpa_service_config.json 读取）

        Args:
            device_id: 设备 ID，用于截图按设备分目录
            match_id: 对局 ID（可选），体现在截图文件名中
        """
        from rpa_service_app.game_hall.game_entry_module import close_game_app
        return close_game_app(device_id, match_id)

    def start_next_round(self, device_id: str = '', match_id: str = '', room_id: str = '') -> str:
        """开始下一局 — 有 room_id 时优先匹配房间名称，否则识别"继续游戏"/"快速开始"/"准备"

        Args:
            device_id: 设备 ID，用于截图按设备分目录
            match_id: 对局 ID（可选），体现在截图文件名中
            room_id: 房间 ID/名称（可选），有值时优先在屏幕上查找并点击该房间
        """
        from rpa_service_app.game_hall.game_entry_module import start_next_round
        return start_next_round(device_id, match_id, room_id)

    def ready_game(self, action: str = 'call', device_id: str = '', match_id: str = '') -> str:
        """初始化对局：先开始下一局，再叫/不叫地主

        Args:
            action: 叫地主操作类型，"call"=叫地主，"pass"=不叫地主
            device_id: 设备 ID，用于截图按设备分目录
            match_id: 对局 ID（可选），体现在截图文件名中
        """
        from rpa_service_app.game_hall.game_entry_module import ready_game
        return ready_game(action, device_id, match_id)

    def detect_game_perception(self, device_id: str = '', match_id: str = '') -> str:
        """游戏感知检测 — 每次心跳 tick 调用

        Args:
            device_id: 设备 ID
            match_id: 对局 ID（可选）
        """
        from rpa_service_app.game_hall.game_entry_module import detect_game_perception
        result = detect_game_perception(device_id, match_id)
        return json.dumps(result, ensure_ascii=False) if result else json.dumps(None)

    def detect_hosted_perception(self, device_id: str = '', match_id: str = '') -> str:
        """托管感知检测 — 识别"点击取消托管"后自动取消托管并上抛结果

        Args:
            device_id: 设备 ID
            match_id: 对局 ID（可选）
        """
        from rpa_service_app.game_hall.game_entry_module import detect_hosted_perception
        result = detect_hosted_perception(device_id, match_id)
        return json.dumps(result, ensure_ascii=False) if result else json.dumps(None)

    def call_card_recognition_api(self, screenshot_url: str = '', device_id: str = '') -> str:
        """调用牌面识别接口

        Args:
            screenshot_url: 截图的网络地址 (ws:// 或 http:// URL)
            device_id: 设备 ID（可选）
        """
        from rpa_service_app.game_hall.game_entry_module import call_card_recognition_api
        result = call_card_recognition_api(screenshot_url, device_id)
        return json.dumps(result, ensure_ascii=False)

    def execute_scene_action(self, action_payload_json: str) -> str:
        """执行场景动作 — 阶段4主入口（出牌/不出）

        Args:
            action_payload_json: JSON 字符串，包含 action/cards/device_id/match_id
        """
        from rpa_service_app.game_hall.game_entry_module import execute_scene_action
        return execute_scene_action(action_payload_json)

    def cancel_heartbeat_wait(self, robot_id: str = '') -> str:
        """取消心跳等待，强制进入下一轮感知检测

        Args:
            robot_id: 设备 ID（可选，不传则取消当前全局心跳等待）
        """
        from rpa_service_app.game_hall.game_entry_module import cancel_event_wait
        return cancel_event_wait(robot_id)

    def register_device(self, data: str = '') -> str:
        """触发远端注册接口 — 引擎启动后、云端链接初始化时调用

        从 rpa_service_config.json 读取 register_api_path 等配置，
        向客户端注册接口 POST 设备信息，支持重试。

        Args:
            data: JSON 字符串，可选字段 device_id/ws_port/target_id/role；
                  空字符串则全部从配置文件读取
        """
        from rpa_service_app.game_hall.game_entry_module import register_device
        return register_device(data)

    def unregister_device(self, data: str = '') -> str:
        """触发远端注销接口 — 引擎退出或设备离线时调用

        从 rpa_service_config.json 读取 unregister_api_path 等配置，
        向客户端注销接口 DELETE 设备信息。

        Args:
            data: JSON 字符串或纯字符串 device_id；
                  空字符串则从配置文件读取 device_id
        """
        from rpa_service_app.game_hall.game_entry_module import unregister_device
        return unregister_device(data)


__all__ = ["GameEntryRemoteObject"]