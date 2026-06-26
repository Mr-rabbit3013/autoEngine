# -*- coding:utf-8 -*-
"""
CardCounterRemoteObject — @called_remote_function 远程对象（多设备版）

所有方法第一参数为 device_id，支持多设备并发。

远程调用示例 (Client 端):
  class MyCardCounter(RemoteObject):
      def __init__(self):
          self.cls_name = 'CardCounterRemoteObject'
          self.package_name = 'rpa_service_app.card_game.card_counter_remote_object'
          super().__init__(self.package_name, self.cls_name)

      @called_remote_function
      def start_deck(self, device_id): return

      @called_remote_function
      def calc_remaining(self, device_id, played_cards): return

  obj = MyCardCounter()
  obj.start_deck('device_001')
  obj.calc_remaining('device_001', '3,3,4,5,B')
"""
import json


class CardCounterRemoteObject:
    """
    斗地主记牌器远程业务对象（多设备版）。

    __init__ 签名兼容 RemoteObject:
      CardCounterRemoteObject(package_name, cls_name, is_new_obj, init_func)
    """

    def __init__(self, package_name='', cls_name='', is_new_obj=True, init_func=''):
        self._package_name = package_name
        self._cls_name = cls_name

    # ------------------------------------------------------------------
    # 牌局生命周期
    # ------------------------------------------------------------------
    def start_deck(self, device_id: str) -> str:
        """为设备创建/重置记牌器，开始新一局"""
        from rpa_service_app.card_game.card_counter_module import start_deck
        return start_deck(device_id)

    def reset_deck(self, device_id: str) -> str:
        """重置该设备的记牌器为初始状态"""
        from rpa_service_app.card_game.card_counter_module import reset_deck
        return reset_deck(device_id)

    def remove_deck(self, device_id: str) -> str:
        """移除该设备的记牌器"""
        from rpa_service_app.card_game.card_counter_module import remove_deck
        return remove_deck(device_id)

    # ------------------------------------------------------------------
    # 记牌核心操作
    # ------------------------------------------------------------------
    def calc_remaining(self, device_id: str, played_cards_str: str) -> str:
        """记录已出牌，返回全局剩余牌"""
        from rpa_service_app.card_game.card_counter_module import calc_remaining_cards
        return calc_remaining_cards(device_id, played_cards_str)

    def set_my_hand(self, device_id: str, my_hand_str: str) -> str:
        """设置自己手牌，返回对手剩余牌"""
        from rpa_service_app.card_game.card_counter_module import calc_my_hand_remaining
        return calc_my_hand_remaining(device_id, my_hand_str)

    # ------------------------------------------------------------------
    # 查询
    # ------------------------------------------------------------------
    def get_stats(self, device_id: str) -> str:
        """获取牌局完整统计"""
        from rpa_service_app.card_game.card_counter_module import get_card_stats
        return get_card_stats(device_id)

    def get_opponent_remaining(self, device_id: str) -> str:
        """获取对手可能持有的剩余牌"""
        from rpa_service_app.card_game.card_counter_module import get_opponent_remaining
        return get_opponent_remaining(device_id)

    def get_my_hand(self, device_id: str) -> str:
        """获取自己当前手牌"""
        from rpa_service_app.card_game.card_counter_module import get_my_hand
        return get_my_hand(device_id)

    # ------------------------------------------------------------------
    # 手动修正（覆盖式设置）
    # ------------------------------------------------------------------
    def set_played_cards(self, device_id: str, played_cards_str: str) -> str:
        """手动设置全局已出牌（覆盖，用于修正异常）"""
        from rpa_service_app.card_game.card_counter_module import set_played_cards
        return set_played_cards(device_id, played_cards_str)

    def set_my_hand_cards(self, device_id: str, my_hand_str: str) -> str:
        """手动设置自己手牌（覆盖，用于修正异常）"""
        from rpa_service_app.card_game.card_counter_module import set_my_hand_cards
        return set_my_hand_cards(device_id, my_hand_str)

    # ------------------------------------------------------------------
    # 手牌定位器
    # ------------------------------------------------------------------
    def set_card_locator_params(self, device_id: str, params_json: str) -> str:
        """设置手牌定位器参数（不同设备/分辨率需配置不同参数）"""
        from rpa_service_app.card_game.card_counter_module import set_card_locator_params
        return set_card_locator_params(device_id, params_json)

    def get_my_hand_coords(self, device_id: str, my_hand_str: str = "") -> str:
        """基于定位器推算手牌中每张牌的屏幕坐标"""
        from rpa_service_app.card_game.card_counter_module import get_my_hand_coords
        return get_my_hand_coords(device_id, my_hand_str)

    # ------------------------------------------------------------------
    # 牌区域分类器
    # ------------------------------------------------------------------
    def set_card_classifier_params(self, device_id: str, params_json: str) -> str:
        """设置牌区域分类器参数（screen_width/screen_height）"""
        from rpa_service_app.card_game.card_counter_module import set_card_classifier_params
        return set_card_classifier_params(device_id, params_json)

    def classify_card_position(self, device_id: str, center_json: str = "", bbox_json: str = "") -> str:
        """根据牌的坐标判断其所属区域（底牌/左玩家/右玩家/自己手牌）"""
        from rpa_service_app.card_game.card_counter_module import classify_card_position
        return classify_card_position(device_id, center_json, bbox_json)

    def get_card_classifier_regions(self, device_id: str) -> str:
        """获取牌区域分类器的边界信息"""
        from rpa_service_app.card_game.card_counter_module import get_card_classifier_regions
        return get_card_classifier_regions(device_id)

    # ------------------------------------------------------------------
    # 管理
    # ------------------------------------------------------------------
    def list_decks(self) -> str:
        """列出所有设备牌局"""
        from rpa_service_app.card_game.card_counter_module import list_decks
        return list_decks()

    def get_card_info(self) -> str:
        """获取牌面定义"""
        from rpa_service_app.card_game.card_counter_module import get_card_ranks
        return get_card_ranks()


__all__ = ["CardCounterRemoteObject"]