# -*- coding:utf-8 -*-
"""
斗地主记牌器 — 业务函数模块（多设备版）

每个设备 ID 拥有独立的牌局状态，支持并发。
每个对局 (match_id) 唯一标识一局游戏。

斗地主牌组: 2~9 各4张, X(表示10) 各4张, J/Q/K/A 各4张, 2 四张, L(小王)/B(大王) 各1张, 总计54张

远程调用示例:
  invoke_native_method(
      className='rpa_service_app.card_game.card_counter_module',
      methodName='start_deck',
      parameterTypes=['str'],
      params=['device_001']
  )

手牌定位器使用示例:
  invoke_native_method(
      className='rpa_service_app.card_game.card_counter_module',
      methodName='set_card_locator_params',
      parameterTypes=['str', 'str'],
      params=['device_001', '{"card_center_Y": 760, "card_center_X": 496, "single_card_w": 35, "gap_ratio": 0.15}']
  )
  invoke_native_method(
      className='rpa_service_app.card_game.card_counter_module',
      methodName='get_my_hand_coords',
      parameterTypes=['str', 'str'],
      params=['device_001', '3,4,5,6,7,8,9,X,J,Q,K,A,2,L']
  )
"""
import json
import threading
import time
import uuid
from typing import Any, Dict, List, Optional, Tuple


# ============================================================
# 斗地主手牌定位器
# ============================================================
class DoudizhuCardLocator:
    """斗地主手牌定位器 - 自动计算手牌坐标

    特性:
    - 无需手动设定左右边界：仅通过 3 个参数即可自动排布所有牌
    - 奇/偶数规则完美适配：奇数牌中间牌压中线，偶数牌中间缝隙压中线
    - 动态出牌无压力：打出牌后只需更新手牌数，公式自动重新计算坐标
    - 多分辨率可复用：不同分辨率仅需调整 card_center_Y/X、single_card_w 三个参数
    """

    def __init__(
        self,
        card_center_Y: float,
        card_center_X: float,
        single_card_w: float,
        gap_ratio: float = 0.15
    ):
        """
        初始化手牌定位器

        Args:
            card_center_Y: 所有牌的垂直中心 Y 坐标（固定）
            card_center_X: 整组牌的水平对称中心（游戏手牌中线）
            single_card_w: 单张卡牌的像素宽度
            gap_ratio: 牌间隙占单牌宽度的比例（0~0.5，默认0.15适配游戏重叠效果）
        """
        self.card_center_Y = card_center_Y
        self.card_center_X = card_center_X
        self.single_card_w = single_card_w
        self.gap_ratio = gap_ratio

        # 自动计算单牌中心间距
        self.step = self.single_card_w * (1 + gap_ratio)

    def get_single_card_center(self, total_cards: int, card_idx: int) -> Tuple[float, float]:
        """
        计算单张牌的中心坐标

        Args:
            total_cards: 当前剩余手牌总数 N
            card_idx: 牌的序号 i（从左到右，0~N-1）

        Returns:
            (center_x, center_y) 像素坐标
        """
        N = total_cards
        i = card_idx

        if N <= 0:
            raise ValueError("手牌数量不能为0")
        if not (0 <= i < N):
            raise ValueError(f"序号超出范围，当前总牌数{N}，序号范围0~{N-1}")

        # 相对对称中心的偏移量（奇/偶数自动适配）
        offset = i - (N - 1) / 2
        # 最终 X 坐标（围绕 card_center_X 对称分布）
        center_x = self.card_center_X + offset * self.step

        return (round(center_x, 1), self.card_center_Y)

    def get_all_cards_coords(self, total_cards: int) -> List[Tuple[float, float]]:
        """批量获取当前所有牌的中心坐标"""
        return [self.get_single_card_center(total_cards, idx) for idx in range(total_cards)]

    def get_card_bounds(self, total_cards: int) -> Tuple[float, float]:
        """
        反推手牌区域的实际左右边界

        Args:
            total_cards: 当前剩余手牌总数

        Returns:
            (left_bound, right_bound) 手牌区域的实际左右 X 边界
        """
        # 最左牌的左边缘
        left_card_center = self.get_single_card_center(total_cards, 0)[0]
        left_bound = left_card_center - self.single_card_w / 2
        # 最右牌的右边缘
        right_card_center = self.get_single_card_center(total_cards, total_cards - 1)[0]
        right_bound = right_card_center + self.single_card_w / 2

        return (round(left_bound, 1), round(right_bound, 1))


# ============================================================
# 斗地主牌区域分类器
# ============================================================

# 每个设备ID的分类器默认Y值参数（R28M701VJTJ 待调参后填入）
DEFAULT_DEVICE_CLASSIFIER_CONFIGS = {
    "RFCX60B0LBN": {
        "screen_width": 2080,
        "screen_height": 960,
        "bottom_cards_y_end": 240,      # 0.25 * 960
        "player_play_y_end": 432,       # 0.45 * 960
        "self_play_y_end": 576,         # 0.60 * 960
    },
    "R28M701VJTJ": {
        "screen_width": 2027,
        "screen_height": 960,
        "bottom_cards_y_end": 70,       # 底牌 Y≈36, 出牌 Y≈179, 取70分隔
        "player_play_y_end": 280,       # 对手出牌 Y≈179~243, 自己出牌 Y≈326, 取280分隔
        "self_play_y_end": 470,         # 自己手牌 Y≈479起, 取470让手牌全部归手牌区
        "center_x": 600,               # 左边出牌 X≈266~376, 右边出牌 X≈880~1206, 取600分隔
    },
    "10AD952G9H000G2": {
        "screen_width": 2123,
        "screen_height": 960,
        "bottom_cards_y_end": 240,      # 底牌 Y≈52~55, 取240覆盖
        "player_play_y_end": 432,       # 0.45 * 960
        "self_play_y_end": 700,         # 自己出牌 Y≈487~579, 自己手牌(王牌/2) Y≈723~749, 取700分隔
    },
    "QOIJNZSCEAUC75Z5": {
        "screen_width": 2123,
        "screen_height": 960,
        "bottom_cards_y_end": 240,      # 底牌 Y≈52~55, 取240覆盖
        "player_play_y_end": 432,       # 0.45 * 960
        "self_play_y_end": 700,         # 自己出牌 Y≈487~579, 自己手牌(王牌/2) Y≈723~749, 取700分隔
    },
}


# ============================================================
# 设备定位器默认配置
# ============================================================
DEFAULT_DEVICE_LOCATOR_CONFIGS = {
    "RFCX60B0LBN": {
        "card_center_Y": 760,    # 斗地主手牌中心Y
        "card_center_X": 1040,  # 2080/2
        "single_card_w": 35,    # 单牌宽度
        "gap_ratio": 0.15,      # 间隙比例
    },
    "R28M701VJTJ": {
        "card_center_Y": 760,   # 斗地主手牌中心Y
        "card_center_X": 1013,  # 2027/2
        "single_card_w": 35,    # 单牌宽度
        "gap_ratio": 0.15,      # 间隙比例
    },
    "10AD952G9H000G2": {
        "card_center_Y": 760,   # 斗地主手牌中心Y
        "card_center_X": 1061,  # 2123/2
        "single_card_w": 35,    # 单牌宽度
        "gap_ratio": 0.15,      # 间隙比例
    },
    "QOIJNZSCEAUC75Z5": {
        "card_center_Y": 760,   # 斗地主手牌中心Y
        "card_center_X": 1061,  # 2123/2
        "single_card_w": 35,    # 单牌宽度
        "gap_ratio": 0.15,      # 间隙比例
    },
}


def get_classifier_config_for_device(device_id: str) -> Optional[dict]:
    """获取设备的分类器默认配置

    Args:
        device_id: 设备ID

    Returns:
        配置字典 {screen_width, screen_height, bottom_cards_y_end, ...}，不存在返回 None
    """
    config = DEFAULT_DEVICE_CLASSIFIER_CONFIGS.get(device_id)
    if config:
        return config.copy()
    return None


class DoudizhuCardClassifier:
    """斗地主牌区域分类器 - 根据屏幕坐标判断牌属于哪个区域

    屏幕分区（从上往下）:
      - 底牌区: 0 ~ bottom_cards_y_end
      - 对手出牌区: bottom_cards_y_end ~ player_play_y_end (左半=左边玩家，右半=右边玩家)
      - 自己打出区: player_play_y_end ~ self_play_y_end
      - 自己手牌区: self_play_y_end ~ screen_height

    特性:
    - 支持绝对Y值参数（直接指定分界线像素坐标），更直观
    - 未传Y值时 fallback 到比例计算（保持向后兼容）
    - 支持传入牌中心坐标或 bbox 坐标
    """

    def __init__(self, screen_width: int, screen_height: int,
                 bottom_cards_y_end: float = None,
                 player_play_y_end: float = None,
                 self_play_y_end: float = None,
                 center_x: float = None):
        """
        初始化牌区域分类器

        Args:
            screen_width: 屏幕宽度（像素）
            screen_height: 屏幕高度（像素）
            bottom_cards_y_end: 底牌区下边界Y坐标（绝对值）。不传时默认 0.25*H
            player_play_y_end: 对手出牌区下边界Y坐标（绝对值）。不传时默认 0.45*H
            self_play_y_end: 自己打出区下边界Y坐标（绝对值）。不传时默认 0.60*H
            center_x: 对手出牌区左右分界X坐标（绝对值）。不传时默认 0.5*W
        """
        self.W = screen_width
        self.H = screen_height
        # 绝对Y值参数，None 时 fallback 到比例计算
        self.bottom_cards_y_end = bottom_cards_y_end if bottom_cards_y_end is not None else self.H * 0.25
        self.player_play_y_end = player_play_y_end if player_play_y_end is not None else self.H * 0.45
        self.self_play_y_end = self_play_y_end if self_play_y_end is not None else self.H * 0.60
        self.center_x = center_x if center_x is not None else self.W * 0.5

    def print_debug_info(self):
        """打印区域边界调试信息"""
        print("=== 区域边界调试信息 ===")
        print(f"屏幕尺寸: {self.W} x {self.H}")
        print(f"底牌区: 0 ~ {self.bottom_cards_y_end:.1f} (Y)")
        print(f"对手出牌区: {self.bottom_cards_y_end:.1f} ~ {self.player_play_y_end:.1f} (Y)")
        print(f"自己打出区: {self.player_play_y_end:.1f} ~ {self.self_play_y_end:.1f} (Y)")
        print(f"自己手牌区: {self.self_play_y_end:.1f} ~ {self.H} (Y)")
        print(f"水平中线: {self.center_x:.1f} (X)\n")

    def classify_card(self, *, center: Optional[Tuple[float, float]] = None,
                      bbox: Optional[Tuple[float, float, float, float]] = None) -> str:
        """
        根据牌的坐标判断其所属区域

        Args:
            center: 牌中心坐标 (cx, cy)
            bbox: 牌边界框坐标 (x1, y1, x2, y2)

        Returns:
            区域名称: "底牌" / "左边玩家出牌" / "右边玩家出牌" / "自己打出的牌" / "自己手牌"
        """
        if center is not None:
            cx, cy = center
        elif bbox is not None:
            x1, y1, x2, y2 = bbox
            cx = (x1 + x2) / 2
            cy = (y1 + y2) / 2
        else:
            raise ValueError("必须传入 center 或 bbox 其中一个参数")

        if cy < self.bottom_cards_y_end:
            return "底牌"
        elif cy < self.player_play_y_end:
            if cx < self.center_x:
                return "左边玩家出牌"
            else:
                return "右边玩家出牌"
        elif cy < self.self_play_y_end:
            return "自己打出的牌"
        else:
            return "自己手牌"

    def get_region_bounds(self) -> Dict[str, Any]:
        """获取各区域的边界信息（用于调试/可视化）"""
        return {
            "screen_width": self.W,
            "screen_height": self.H,
            "regions": {
                "底牌": {"y_min": 0, "y_max": self.bottom_cards_y_end},
                "左边玩家出牌": {
                    "y_min": self.bottom_cards_y_end, "y_max": self.player_play_y_end,
                    "x_min": 0, "x_max": self.center_x,
                },
                "右边玩家出牌": {
                    "y_min": self.bottom_cards_y_end, "y_max": self.player_play_y_end,
                    "x_min": self.center_x, "x_max": self.W,
                },
                "自己打出的牌": {
                    "y_min": self.player_play_y_end, "y_max": self.self_play_y_end,
                },
                "自己手牌": {"y_min": self.self_play_y_end, "y_max": self.H},
            },
        }

    def classify_cards_by_region(self, objects: list) -> Dict[str, list]:
        """将识别接口返回的 objects 按区域分组

        识别接口返回格式:
          [{"label": "7", "coordinate": [x, y], "shape": [w, h]}, ...]

        返回格式:
          {
              "底牌": [{"label": "7", "center": (x, y), "shape": (w, h)}, ...],
              "左边玩家出牌": [...],
              "右边玩家出牌": [...],
              "自己打出的牌": [...],
              "自己手牌": [...],
          }

        Args:
            objects: 识别接口返回的对象列表

        Returns:
            按区域分组的字典
        """
        result = {
            "底牌": [],
            "左边玩家出牌": [],
            "右边玩家出牌": [],
            "自己打出的牌": [],
            "自己手牌": [],
        }

        for obj in objects:
            label = obj.get("label", "")
            coord = obj.get("coordinate", [0, 0])
            shape = obj.get("shape", [0, 0])
            cx, cy = float(coord[0]), float(coord[1])
            w, h = float(shape[0]), float(shape[1])

            region = self.classify_card(center=(cx, cy))

            result[region].append({
                "label": label,
                "center": (cx, cy),
                "shape": (w, h),
            })

        return result


def _generate_match_id(device_id: str) -> str:
    """为设备生成新的对局 ID (UUID 短哈希格式)

    格式: match_{8位hex}
    如: match_a3f9b21c

    Args:
        device_id: 设备 ID

    Returns:
        唯一对局 ID
    """
    short_uuid = uuid.uuid4().hex[:8]
    return f"match_{short_uuid}"


# ============================================================
# 牌面定义
# ============================================================
CARD_RANKS = ['3', '4', '5', '6', '7', '8', '9', 'X', 'J', 'Q', 'K', 'A', '2', 'L', 'B']

CARD_TOTAL_COUNT = {
    '3': 4, '4': 4, '5': 4, '6': 4, '7': 4, '8': 4, '9': 4,
    'X': 4, 'J': 4, 'Q': 4, 'K': 4, 'A': 4, '2': 4,
    'L': 1, 'B': 1,
}

# 牌面显示名映射（用于人类可读输出）
CARD_DISPLAY_NAMES = {
    '3': '3', '4': '4', '5': '5', '6': '6', '7': '7', '8': '8', '9': '9',
    'X': '10', 'J': 'J', 'Q': 'Q', 'K': 'K', 'A': 'A', '2': '2',
    'L': '小王', 'B': '大王',
}

TOTAL_CARDS = 54


# ============================================================
# 单设备牌局状态
# ============================================================
class DeviceDeck:
    """单个设备的牌局状态"""

    def __init__(self, device_id: str):
        self.device_id = device_id
        self.match_id: str = ""                    # 当前对局 ID (唯一标识一局游戏)
        self.played_cards: Dict[str, int] = {}     # 全局已出的牌 {牌面: 出牌次数}
        self.my_hand: Dict[str, int] = {}          # 自己手牌 {牌面: 持有数量}
        self.locator: Optional[DoudizhuCardLocator] = None    # 手牌定位器（可选）
        self.classifier: Optional[DoudizhuCardClassifier] = None  # 牌区域分类器（可选）
        self.play_button_coords: Optional[Dict[str, int]] = None  # "出牌"按钮记忆坐标 {"x": int, "y": int}
        self.pass_button_coords: Optional[Dict[str, int]] = None  # "不出"按钮记忆坐标 {"x": int, "y": int}
        self.recognized_hand_cards: Optional[List[Dict[str, Any]]] = None  # 识别接口返回的手牌坐标 [{"label": "3", "x": float, "y": float}, ...]
        self.created_at = time.time()
        self.updated_at = time.time()
        self._touch()

        # 初始化设备默认记忆坐标
        self._init_default_play_button_coords()

    def _init_default_play_button_coords(self):
        """根据 device_id 初始化"出牌"按钮的默认记忆坐标"""
        _DEFAULT_PLAY_BUTTON_COORDS = {
            "10AD952G9H000G2": {"x": 1592, "y": 564},
            "QOIJNZSCEAUC75Z5": {"x": 1592, "y": 564},
            "RFCX60B0LBN": {"x": 1592, "y": 564},
        }
        coords = _DEFAULT_PLAY_BUTTON_COORDS.get(self.device_id)
        if coords:
            self.play_button_coords = coords

        # 初始化"不出"按钮的默认记忆坐标
        self._init_default_pass_button_coords()

    def _init_default_pass_button_coords(self):
        """根据 device_id 初始化"不出"按钮的默认记忆坐标"""
        _DEFAULT_PASS_BUTTON_COORDS = {
            "10AD952G9H000G2": {"x": 843, "y": 564},
            "QOIJNZSCEAUC75Z5": {"x": 843, "y": 564},
            "RFCX60B0LBN": {"x": 818, "y": 564},
        }
        coords = _DEFAULT_PASS_BUTTON_COORDS.get(self.device_id)
        if coords:
            self.pass_button_coords = coords

    def _touch(self):
        self.updated_at = time.time()

    def reset(self):
        """重置牌局为初始状态，生成新的对局 ID

        保留的（屏幕参数不会因新一局而改变）:
          - locator（手牌定位器）
          - classifier（牌区域分类器）
        重置的（每局都会变化）:
          - played_cards / my_hand（记牌器数据）
          - recognized_hand_cards（识别接口手牌坐标）
          - play_button_coords（出牌按钮记忆坐标）
        """
        self.match_id = _generate_match_id(self.device_id)
        self.played_cards = {}
        self.my_hand = {}
        self.recognized_hand_cards = None
        self.play_button_coords = None
        self.pass_button_coords = None
        # 重新初始化设备默认出牌/不出按钮坐标
        self._init_default_play_button_coords()
        # locator 和 classifier 保留（屏幕参数不会因新一局而改变）
        self._touch()

    def add_played(self, cards_str: str) -> Dict[str, Any]:
        """记录已出牌"""
        cards = _parse_card_list(cards_str)
        for card in cards:
            self.played_cards[card] = self.played_cards.get(card, 0) + 1
        self._touch()
        return self.build_info()

    def set_my_hand(self, cards_str: str) -> Dict[str, Any]:
        """设置自己手牌（覆盖），返回对手剩余牌信息"""
        cards = _parse_card_list(cards_str)
        self.my_hand = {}
        for card in cards:
            self.my_hand[card] = self.my_hand.get(card, 0) + 1
        self._touch()
        return self.get_my_hand_remaining()

    def set_played_cards(self, cards_str: str) -> Dict[str, Any]:
        """手动设置全局已出牌（覆盖，用于修正）"""
        cards = _parse_card_list(cards_str)
        self.played_cards = {}
        for card in cards:
            self.played_cards[card] = self.played_cards.get(card, 0) + 1
        self._touch()
        return self.build_info()

    def set_my_hand_cards(self, cards_str: str) -> Dict[str, Any]:
        """手动设置自己手牌（覆盖，用于修正）"""
        return self.set_my_hand(cards_str)

    def get_remaining(self) -> Dict[str, Any]:
        """获取全局剩余牌"""
        return self.build_info()

    def get_my_hand_remaining(self) -> Dict[str, Any]:
        """获取对手可能持有的剩余牌（全局剩余 - 自己手牌）"""
        opponent = {}
        for rank in CARD_RANKS:
            total = CARD_TOTAL_COUNT[rank]
            played = self.played_cards.get(rank, 0)
            my_count = self.my_hand.get(rank, 0)
            opponent_count = total - played - my_count
            if opponent_count > 0:
                opponent[rank] = opponent_count
        return {
            "device_id": self.device_id,
            "match_id": self.match_id,
            "opponent_remaining": opponent,
            "opponent_total": sum(opponent.values()),
            "my_hand": dict(self.my_hand),
            "my_total": sum(self.my_hand.values()),
        }

    def get_my_hand(self) -> Dict[str, Any]:
        """获取自己手牌详情"""
        my_remaining = {}
        for rank in CARD_RANKS:
            count = self.my_hand.get(rank, 0)
            if count > 0:
                my_remaining[rank] = count
        return {
            "device_id": self.device_id,
            "match_id": self.match_id,
            "my_hand": my_remaining,
            "my_total": sum(my_remaining.values()),
        }

    def build_info(self) -> Dict[str, Any]:
        """构建完整的剩余牌信息"""
        remaining = {}
        for rank in CARD_RANKS:
            total = CARD_TOTAL_COUNT[rank]
            played = self.played_cards.get(rank, 0)
            remaining[rank] = total - played

        played_total = sum(self.played_cards.values())
        my_total = sum(self.my_hand.values())

        return {
            "device_id": self.device_id,
            "match_id": self.match_id,
            "remaining": remaining,
            "remaining_total": TOTAL_CARDS - played_total,
            "played": dict(self.played_cards),
            "played_total": played_total,
            "my_hand": dict(self.my_hand),
            "my_total": my_total,
        }

    def set_classifier(self, screen_width: int, screen_height: int,
                       bottom_cards_y_end: float = None,
                       player_play_y_end: float = None,
                       self_play_y_end: float = None,
                       center_x: float = None) -> Dict[str, Any]:
        """设置牌区域分类器参数

        优先级：手动传入 > 设备默认配置表 > 比例fallback(0.25/0.45/0.60)

        Args:
            screen_width: 屏幕宽度（像素）
            screen_height: 屏幕高度（像素）
            bottom_cards_y_end: 底牌区下边界Y（可选，None时自动从设备配置或比例取）
            player_play_y_end: 对手出牌区下边界Y（可选，None时自动取）
            self_play_y_end: 自己打出区下边界Y（可选，None时自动取）
            center_x: 对手出牌区左右分界X（可选，None时自动从设备配置或0.5*W取）

        Returns:
            分类器配置信息
        """
        # 自动加载该设备的默认配置（如果用户没传Y值）
        defaults = DEFAULT_DEVICE_CLASSIFIER_CONFIGS.get(self.device_id)
        if defaults:
            bottom_cards_y_end = bottom_cards_y_end if bottom_cards_y_end is not None else defaults.get("bottom_cards_y_end")
            player_play_y_end = player_play_y_end if player_play_y_end is not None else defaults.get("player_play_y_end")
            self_play_y_end = self_play_y_end if self_play_y_end is not None else defaults.get("self_play_y_end")
            center_x = center_x if center_x is not None else defaults.get("center_x")

        self.classifier = DoudizhuCardClassifier(
            screen_width=screen_width,
            screen_height=screen_height,
            bottom_cards_y_end=bottom_cards_y_end,
            player_play_y_end=player_play_y_end,
            self_play_y_end=self_play_y_end,
            center_x=center_x,
        )
        self._touch()
        return {
            "device_id": self.device_id,
            "match_id": self.match_id,
            "classifier": self.classifier.get_region_bounds(),
        }

    def classify_card_position(self, *, center: Optional[Tuple[float, float]] = None,
                                bbox: Optional[Tuple[float, float, float, float]] = None) -> Dict[str, Any]:
        """根据坐标判断牌所属区域

        Args:
            center: 牌中心坐标 (cx, cy)
            bbox: 牌边界框坐标 (x1, y1, x2, y2)

        Returns:
            分类结果信息
        """
        if not self.classifier:
            return {
                "device_id": self.device_id,
                "match_id": self.match_id,
                "region": None,
                "error": "分类器未配置，请先调用 set_card_classifier_params",
            }

        region = self.classifier.classify_card(center=center, bbox=bbox)

        # 提取原始坐标供参考
        if center is not None:
            cx, cy = center
        elif bbox is not None:
            x1, y1, x2, y2 = bbox
            cx = (x1 + x2) / 2
            cy = (y1 + y2) / 2
        else:
            cx, cy = None, None

        result = {
            "device_id": self.device_id,
            "match_id": self.match_id,
            "region": region,
        }
        if cx is not None and cy is not None:
            result["center"] = {"x": cx, "y": cy}

        return result

    def set_locator(self, card_center_Y: float, card_center_X: float,
                    single_card_w: float, gap_ratio: float = 0.15) -> Dict[str, Any]:
        """设置手牌定位器参数

        Args:
            card_center_Y: 所有牌的垂直中心 Y 坐标
            card_center_X: 整组牌的水平对称中心 X 坐标
            single_card_w: 单张卡牌的像素宽度
            gap_ratio: 牌间隙占单牌宽度的比例

        Returns:
            定位器配置信息
        """
        self.locator = DoudizhuCardLocator(
            card_center_Y=card_center_Y,
            card_center_X=card_center_X,
            single_card_w=single_card_w,
            gap_ratio=gap_ratio,
        )
        self._touch()
        return {
            "device_id": self.device_id,
            "match_id": self.match_id,
            "locator": {
                "card_center_Y": self.locator.card_center_Y,
                "card_center_X": self.locator.card_center_X,
                "single_card_w": self.locator.single_card_w,
                "gap_ratio": self.locator.gap_ratio,
                "step": self.locator.step,
            },
        }

    def get_my_hand_coords(self, cards_str: str = "") -> Dict[str, Any]:
        """基于定位器推算手牌中每张牌的屏幕坐标

        手牌按牌面大小排序（从小到大: 3~2, L, B），然后根据总数计算坐标。
        每张牌在屏幕上从左到右排列，相同牌面的多张牌按序排列。

        Args:
            cards_str: 逗号分隔的手牌面。为空时使用已记录的 my_hand。

        Returns:
            手牌坐标映射信息
        """
        # 定位器未配置，根据 device_id 自动创建
        if not self.locator:
            config = DEFAULT_DEVICE_LOCATOR_CONFIGS.get(self.device_id)
            if config:
                self.locator = DoudizhuCardLocator(
                    card_center_Y=config.get("card_center_Y", 760),
                    card_center_X=config.get("card_center_X", 1000),
                    single_card_w=config.get("single_card_w", 35),
                    gap_ratio=config.get("gap_ratio", 0.15),
                )
            else:
                # 无设备配置，返回错误
                return {
                    "device_id": self.device_id,
                    "match_id": self.match_id,
                    "cards": [],
                    "error": "定位器未配置，请先调用 set_card_locator_params",
                }

        # 如果传入 cards_str，解析为手牌列表；否则从 my_hand 展开
        if cards_str and cards_str.strip():
            cards = _parse_card_list(cards_str)
        else:
            cards = _expand_hand_to_list(self.my_hand)

        # 按斗地主牌面大小排序
        cards = _sort_hand_cards(cards)

        total = len(cards)
        if total == 0:
            return {
                "device_id": self.device_id,
                "match_id": self.match_id,
                "cards": [],
                "total": 0,
                "bounds": None,
            }

        coords = self.locator.get_all_cards_coords(total)
        bounds = self.locator.get_card_bounds(total)

        card_list = []
        for idx, (card, (cx, cy)) in enumerate(zip(cards, coords)):
            card_list.append({
                "index": idx,
                "card": card,
                "display": CARD_DISPLAY_NAMES.get(card, card),
                "x": cx,
                "y": cy,
            })

        return {
            "device_id": self.device_id,
            "match_id": self.match_id,
            "cards": card_list,
            "total": total,
            "bounds": bounds,
        }

    def set_play_button_coords(self, x: int, y: int) -> None:
        """记忆"出牌"按钮的点击坐标"""
        self.play_button_coords = {"x": x, "y": y}
        self._touch()

    def get_play_button_coords(self) -> Optional[Dict[str, int]]:
        """获取记忆的"出牌"按钮坐标"""
        return self.play_button_coords

    def set_pass_button_coords(self, x: int, y: int) -> None:
        """记忆"不出"按钮的点击坐标"""
        self.pass_button_coords = {"x": x, "y": y}
        self._touch()

    def get_pass_button_coords(self) -> Optional[Dict[str, int]]:
        """获取记忆的"不出"按钮坐标"""
        return self.pass_button_coords

    def set_recognized_hand_cards(self, cards: List[Dict[str, Any]]) -> None:
        """存储识别接口返回的自己手牌坐标（按区域分类后的"自己手牌"区域）

        Args:
            cards: [{"label": "3", "x": float, "y": float}, ...]
        """
        self.recognized_hand_cards = cards
        self._touch()

    def get_recognized_hand_cards(self) -> Optional[List[Dict[str, Any]]]:
        """获取已存储的识别手牌坐标"""
        return self.recognized_hand_cards

    def get_card_coords_by_label(self, card_label: str) -> Optional[Tuple[float, float]]:
        """根据牌面 label 获取已识别的手牌坐标

        Args:
            card_label: 牌面，如 "3"、"L"、"B"

        Returns:
            (x, y) 坐标元组，未找到返回 None
        """
        if not self.recognized_hand_cards:
            return None
        for card in self.recognized_hand_cards:
            if card.get("label") == card_label:
                return (card.get("x"), card.get("y"))
        return None


# ============================================================
# 多设备牌局管理器
# ============================================================
class CardDeckManager:
    """按设备 ID 管理独立的牌局状态，线程安全"""
    _lock = threading.Lock()
    _decks: Dict[str, DeviceDeck] = {}

    @classmethod
    def get_or_create(cls, device_id: str) -> DeviceDeck:
        """获取或创建设备的牌局"""
        with cls._lock:
            if device_id not in cls._decks:
                cls._decks[device_id] = DeviceDeck(device_id)
            return cls._decks[device_id]

    @classmethod
    def remove(cls, device_id: str) -> bool:
        """移除设备的牌局"""
        with cls._lock:
            if device_id in cls._decks:
                del cls._decks[device_id]
                return True
            return False

    @classmethod
    def list_devices(cls) -> List[Dict[str, Any]]:
        """列出所有设备牌局"""
        with cls._lock:
            return [
                {
                    "device_id": did,
                    "match_id": d.match_id,
                    "played_total": sum(d.played_cards.values()),
                    "my_total": sum(d.my_hand.values()),
                    "created_at": d.created_at,
                    "updated_at": d.updated_at,
                }
                for did, d in cls._decks.items()
            ]


# ============================================================
# 内部辅助
# ============================================================
def _parse_card_list(cards_str: str) -> List[str]:
    """解析逗号分隔的牌面字符串，兼容旧格式自动转换

    转换规则:
      '10' → 'X'，'小王' → 'L'，'大王' → 'B'
    """
    if not cards_str or not cards_str.strip():
        return []
    _ALIAS_MAP = {'10': 'X', '小王': 'L', '大王': 'B'}
    result = []
    for c in cards_str.split(','):
        c = c.strip()
        if c:
            result.append(_ALIAS_MAP.get(c, c))
    return result


# 牌面排序权重（斗地主从小到大: 3~2, L(小王), B(大王)）
_CARD_SORT_WEIGHT = {
    '3': 0, '4': 1, '5': 2, '6': 3, '7': 4, '8': 5, '9': 6,
    'X': 7, 'J': 8, 'Q': 9, 'K': 10, 'A': 11, '2': 12,
    'L': 13, 'B': 14,
}


def _sort_hand_cards(cards: List[str]) -> List[str]:
    """按斗地主牌面大小排序（从小到大: 3~2, L, B）"""
    return sorted(cards, key=lambda c: _CARD_SORT_WEIGHT.get(c, 99))


def _expand_hand_to_list(hand: Dict[str, int]) -> List[str]:
    """将手牌字典 {牌面: 数量} 展开为牌面列表，每张牌重复对应次数

    展开后按牌面大小排序。
    """
    cards = []
    for rank, count in hand.items():
        for _ in range(count):
            cards.append(rank)
    return _sort_hand_cards(cards)


# ============================================================
# 业务函数: invoke_native_method 可调用
# 所有函数第一参数为 device_id
# ============================================================
def start_deck(device_id: str) -> str:
    """为设备创建/重置记牌器，开始新一局

    每次调用都会生成一个新的对局 ID (match_id)，唯一标识本局游戏。

    Args:
        device_id: 设备 ID
    Returns:
        JSON 字符串，包含 device_id、match_id 和确认信息
    """
    deck = CardDeckManager.get_or_create(device_id)
    deck.reset()
    return _success_response({
        "device_id": device_id,
        "match_id": deck.match_id,
    }, "记牌器已初始化")


def reset_deck(device_id: str) -> str:
    """重置该设备的记牌器为初始状态（新一局）

    每次调用都会生成一个新的对局 ID (match_id)，唯一标识新一局游戏。

    Args:
        device_id: 设备 ID
    Returns:
        JSON 字符串，包含 device_id、match_id 和确认信息
    """
    deck = CardDeckManager.get_or_create(device_id)
    deck.reset()
    return _success_response({
        "device_id": device_id,
        "match_id": deck.match_id,
    }, "记牌器已重置")


def calc_remaining_cards(device_id: str, played_cards_str: str) -> str:
    """记录已出牌，返回全局剩余手牌

    Args:
        device_id: 设备 ID
        played_cards_str: 逗号分隔的已出牌面，如 '3,3,4,5,B'（X=10, L=小王, B=大王）
    Returns:
        JSON 字符串
    """
    deck = CardDeckManager.get_or_create(device_id)
    result = deck.add_played(played_cards_str)
    return _success_response(result)


def calc_my_hand_remaining(device_id: str, my_hand_str: str) -> str:
    """设置自己手牌，返回对手可能持有的剩余牌

    Args:
        device_id: 设备 ID
        my_hand_str: 逗号分隔的手牌面，如 '3,4,5,6,7,8,9,X,J,Q,K,A,2,L'（X=10, L=小王, B=大王）
    Returns:
        JSON 字符串
    """
    deck = CardDeckManager.get_or_create(device_id)
    result = deck.set_my_hand(my_hand_str)
    return _success_response(result)


def get_card_stats(device_id: str) -> str:
    """获取该设备牌局的完整统计信息

    Args:
        device_id: 设备 ID
    Returns:
        JSON 字符串（全局剩余、已出牌、自己手牌）
    """
    deck = CardDeckManager.get_or_create(device_id)
    result = deck.get_remaining()
    return _success_response(result)


def get_opponent_remaining(device_id: str) -> str:
    """获取对手可能持有的剩余牌（全局剩余 - 自己手牌）

    Args:
        device_id: 设备 ID
    Returns:
        JSON 字符串
    """
    deck = CardDeckManager.get_or_create(device_id)
    result = deck.get_my_hand_remaining()
    return _success_response(result)


def get_my_hand(device_id: str) -> str:
    """获取自己当前手牌详情

    Args:
        device_id: 设备 ID
    Returns:
        JSON 字符串
    """
    deck = CardDeckManager.get_or_create(device_id)
    result = deck.get_my_hand()
    return _success_response(result)


def set_played_cards(device_id: str, played_cards_str: str) -> str:
    """手动设置全局已出牌（覆盖，用于修正异常情况）

    Args:
        device_id: 设备 ID
        played_cards_str: 逗号分隔的已出牌面，会完全替换当前已出牌记录
    Returns:
        JSON 字符串
    """
    deck = CardDeckManager.get_or_create(device_id)
    result = deck.set_played_cards(played_cards_str)
    return _success_response(result)


def set_my_hand_cards(device_id: str, my_hand_str: str) -> str:
    """手动设置自己手牌（覆盖，用于修正异常情况）

    Args:
        device_id: 设备 ID
        my_hand_str: 逗号分隔的手牌面，会完全替换当前手牌记录
    Returns:
        JSON 字符串
    """
    deck = CardDeckManager.get_or_create(device_id)
    result = deck.set_my_hand_cards(my_hand_str)
    return _success_response(result)


def remove_deck(device_id: str) -> str:
    """移除该设备的记牌器

    Args:
        device_id: 设备 ID
    Returns:
        JSON 字符串
    """
    removed = CardDeckManager.remove(device_id)
    return _success_response({"device_id": device_id, "removed": removed}, "已移除" if removed else "不存在")


def list_decks() -> str:
    """列出所有设备的牌局概要

    Returns:
        JSON 字符串
    """
    result = CardDeckManager.list_devices()
    return _success_response({"devices": result, "total": len(result)})


def get_card_ranks() -> str:
    """获取斗地主所有牌面名称及每种牌的总数

    牌面规则: 2~9 各4张, X(表示10) 各4张, J/Q/K/A 各4张, 2 四张, L(小王)/B(大王) 各1张

    Returns:
        JSON 字符串
    """
    return _success_response({
        "ranks": CARD_RANKS,
        "display_names": dict(CARD_DISPLAY_NAMES),
        "total_count": dict(CARD_TOTAL_COUNT),
        "total_cards": TOTAL_CARDS,
    })


def set_card_locator_params(device_id: str, params_json: str) -> str:
    """设置该设备的手牌定位器参数

    不同设备/分辨率下，仅需调整 card_center_Y、card_center_X、single_card_w 三个参数。
    设置后定位器配置在重置牌局时仍保留（屏幕参数不会因新一局而改变）。

    Args:
        device_id: 设备 ID
        params_json: JSON 字符串，包含定位器参数:
            {
                "card_center_Y": 760,    // 所有牌的垂直中心 Y 坐标
                "card_center_X": 496,    // 整组牌的水平对称中心 X 坐标
                "single_card_w": 35,     // 单张卡牌像素宽度
                "gap_ratio": 0.15        // 牌间隙比例（可选，默认0.15）
            }

    Returns:
        JSON 字符串，包含定位器配置信息
    """
    try:
        params = json.loads(params_json)
        card_center_Y = float(params.get("card_center_Y", 0))
        card_center_X = float(params.get("card_center_X", 0))
        single_card_w = float(params.get("single_card_w", 0))
        gap_ratio = float(params.get("gap_ratio", 0.15))
    except (json.JSONDecodeError, ValueError, TypeError) as e:
        return _error_response(6001, "定位器参数解析失败: %s" % str(e))

    if card_center_Y <= 0 or card_center_X <= 0 or single_card_w <= 0:
        return _error_response(6002, "定位器参数无效: card_center_Y/card_center_X/single_card_w 必须大于0")

    deck = CardDeckManager.get_or_create(device_id)
    result = deck.set_locator(
        card_center_Y=card_center_Y,
        card_center_X=card_center_X,
        single_card_w=single_card_w,
        gap_ratio=gap_ratio,
    )
    return _success_response(result, "定位器配置成功")


def get_my_hand_coords(device_id: str, my_hand_str: str = "") -> str:
    """基于定位器推算手牌中每张牌的屏幕坐标

    手牌按牌面大小排序（从小到大: 3~2, L, B），然后根据总数计算坐标。
    每张牌在屏幕上从左到右排列，相同牌面的多张牌按序排列。

    Args:
        device_id: 设备 ID
        my_hand_str: 逗号分隔的手牌面（可选），为空时使用已记录的手牌
            如 '3,4,5,6,7,8,9,X,J,Q,K,A,2,L'

    Returns:
        JSON 字符串:
        {
            "code": 0,
            "message": "ok",
            "data": {
                "device_id": "...",
                "match_id": "...",
                "cards": [
                    {"index": 0, "card": "3", "display": "3", "x": 470.3, "y": 760},
                    {"index": 1, "card": "4", "display": "4", "x": 481.6, "y": 760},
                    ...
                ],
                "total": 17,
                "bounds": [449.8, 542.3]
            }
        }
    """
    deck = CardDeckManager.get_or_create(device_id)
    result = deck.get_my_hand_coords(my_hand_str)

    if result.get("error"):
        return _error_response(6003, result["error"])

    return _success_response(result)


def set_card_classifier_params(device_id: str, params_json: str) -> str:
    """设置该设备的牌区域分类器参数

    支持两种参数模式:
    1. 仅传 screen_width/screen_height，Y值边界和center_x自动从设备默认配置表加载
    2. 额外传入 Y 值边界和 center_x（bottom_cards_y_end, player_play_y_end, self_play_y_end, center_x）手动覆盖

    屏幕分区规则（从上往下）:
      - 底牌区: 0 ~ bottom_cards_y_end
      - 对手出牌区: bottom_cards_y_end ~ player_play_y_end
        （X < center_x → 左边玩家出牌，X ≥ center_x → 右边玩家出牌）
      - 自己打出区: player_play_y_end ~ self_play_y_end
      - 自己手牌区: self_play_y_end ~ screen_height

    Args:
        device_id: 设备 ID
        params_json: JSON 字符串，包含分类器参数:
            {
                "screen_width": 2027,           // 屏幕宽度（像素）
                "screen_height": 960,           // 屏幕高度（像素）
                "bottom_cards_y_end": 70,       // 底牌区下边界Y（可选，自动从设备配置取）
                "player_play_y_end": 350,       // 对手出牌区下边界Y（可选）
                "self_play_y_end": 450,         // 自己打出区下边界Y（可选）
                "center_x": 600                // 对手出牌区左右分界X（可选，自动从设备配置取）
            }

    Returns:
        JSON 字符串，包含分类器配置信息和区域边界
    """
    try:
        params = json.loads(params_json)
        screen_width = int(params.get("screen_width", 0))
        screen_height = int(params.get("screen_height", 0))

        # Y值边界参数（0 视为未传，使用 None）
        bottom_cards_y_end = float(params.get("bottom_cards_y_end", 0)) or None
        player_play_y_end = float(params.get("player_play_y_end", 0)) or None
        self_play_y_end = float(params.get("self_play_y_end", 0)) or None
        # center_x 参数（0 视为未传，使用 None）
        center_x = float(params.get("center_x", 0)) or None
    except (json.JSONDecodeError, ValueError, TypeError) as e:
        return _error_response(6101, "分类器参数解析失败: %s" % str(e))

    if screen_width <= 0 or screen_height <= 0:
        return _error_response(6102, "分类器参数无效: screen_width/screen_height 必须大于0")

    deck = CardDeckManager.get_or_create(device_id)
    result = deck.set_classifier(
        screen_width=screen_width,
        screen_height=screen_height,
        bottom_cards_y_end=bottom_cards_y_end,
        player_play_y_end=player_play_y_end,
        self_play_y_end=self_play_y_end,
        center_x=center_x,
    )
    return _success_response(result, "分类器配置成功")


def classify_card_position(device_id: str, center_json: str = "", bbox_json: str = "") -> str:
    """根据牌的坐标判断其所属区域（底牌/左边玩家出牌/右边玩家出牌/自己手牌）

    支持传入牌中心坐标或 bbox 边界框坐标，两者二选一。

    Args:
        device_id: 设备 ID
        center_json: JSON 字符串，牌中心坐标 {"x": 950, "y": 80}
        bbox_json: JSON 字符串，牌边界框坐标 {"x1": 930, "y1": 60, "x2": 970, "y2": 100}

    Returns:
        JSON 字符串:
        {
            "code": 0,
            "message": "ok",
            "data": {
                "device_id": "...",
                "match_id": "...",
                "region": "底牌",
                "center": {"x": 950, "y": 80}
            }
        }
    """
    deck = CardDeckManager.get_or_create(device_id)

    center = None
    bbox = None

    if center_json and center_json.strip():
        try:
            c = json.loads(center_json)
            center = (float(c.get("x", 0)), float(c.get("y", 0)))
        except (json.JSONDecodeError, ValueError, TypeError) as e:
            return _error_response(6103, "center 参数解析失败: %s" % str(e))

    if bbox_json and bbox_json.strip():
        try:
            b = json.loads(bbox_json)
            bbox = (float(b.get("x1", 0)), float(b.get("y1", 0)),
                    float(b.get("x2", 0)), float(b.get("y2", 0)))
        except (json.JSONDecodeError, ValueError, TypeError) as e:
            return _error_response(6104, "bbox 参数解析失败: %s" % str(e))

    if center is None and bbox is None:
        return _error_response(6105, "必须传入 center_json 或 bbox_json 其中一个参数")

    result = deck.classify_card_position(center=center, bbox=bbox)

    if result.get("error"):
        return _error_response(6106, result["error"])

    return _success_response(result)


def get_card_classifier_regions(device_id: str) -> str:
    """获取该设备的牌区域分类器边界信息（用于调试/可视化）

    Args:
        device_id: 设备 ID

    Returns:
        JSON 字符串，包含各区域的边界范围
    """
    deck = CardDeckManager.get_or_create(device_id)

    if not deck.classifier:
        return _error_response(6107, "分类器未配置，请先调用 set_card_classifier_params")

    return _success_response(deck.classifier.get_region_bounds())
def _success_response(data: Any = None, message: str = "ok") -> str:
    """构造成功响应 JSON"""
    return json.dumps({
        "code": 0,
        "message": message,
        "data": data,
    }, ensure_ascii=False)


def _error_response(code: int, message: str, data: Any = None) -> str:
    """构造失败响应 JSON"""
    return json.dumps({
        "code": code,
        "message": message,
        "data": data,
    }, ensure_ascii=False)


__all__ = [
    "DeviceDeck",
    "CardDeckManager",
    "DoudizhuCardLocator",
    "DoudizhuCardClassifier",
    "DEFAULT_DEVICE_CLASSIFIER_CONFIGS",
    "DEFAULT_DEVICE_LOCATOR_CONFIGS",
    "get_classifier_config_for_device",
    "start_deck",
    "reset_deck",
    "calc_remaining_cards",
    "calc_my_hand_remaining",
    "get_card_stats",
    "get_opponent_remaining",
    "get_my_hand",
    "set_played_cards",
    "set_my_hand_cards",
    "set_card_locator_params",
    "get_my_hand_coords",
    "set_card_classifier_params",
    "classify_card_position",
    "get_card_classifier_regions",
    "remove_deck",
    "list_decks",
    "get_card_ranks",
    "CARD_RANKS",
    "CARD_TOTAL_COUNT",
    "CARD_DISPLAY_NAMES",
    "TOTAL_CARDS",
]