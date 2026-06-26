# -*- coding:utf-8 -*-
"""
测试：识别接口 + 5区域牌面分类

用法:
  python tests/test_card_classifier_by_image.py [图片路径] [设备ID] [屏幕宽度] [屏幕高度]

  所有参数均可省略，省略时使用下方 DEFAULT_CONFIG 中的默认值。
  优先从 DEFAULT_DEVICE_CLASSIFIER_CONFIGS 加载设备配置。

示例:
  python tests/test_card_classifier_by_image.py                                    # 全部用默认值
  python tests/test_card_classifier_by_image.py screenshots/doudizhu.png           # 仅指定图片
  python tests/test_card_classifier_by_image.py screenshots/doudizhu.png RFCX60B0LBN  # 指定图片+设备ID
  python tests/test_card_classifier_by_image.py screenshots/doudizhu.png RFCX60B0LBN 2080 960  # 全部指定

流程:
  1. 将图片上传到文件服务器，获取 URL
  2. 调用识别接口（card_recognition_api_url），获取 objects
  3. 用 DoudizhuCardClassifier 将 objects 按 5 区域分类
  4. 打印每个区域的牌面列表，验证分类是否正确
"""
import json
import os
import sys

# 将项目根目录加入 sys.path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from rpa_service_app.card_game.card_counter_module import (
    DoudizhuCardClassifier,
    DEFAULT_DEVICE_CLASSIFIER_CONFIGS,
    get_classifier_config_for_device,
)
from rpa_service_app.game_hall.game_entry_module import (
    call_card_recognition_api,
    _load_card_recognition_api_url,
    _load_file_server_url,
    _local_path_to_url,
)
from rpa_service_app.game_hall.screenshot_helper import _SCREENSHOT_BASE_DIR

# ============================================================
# 默认配置（当设备ID不在配置表时使用）
# ============================================================
DEFAULT_CONFIG = {
    # 无问题：
    #       doudizhu_1_5 doudizhu_19_11 doudizhu_25_20 doudizhu_34_17 doudizhu_37_21 doudizhu_43_14 doudizhu_53_3
    #       doudizhu_66_17 doudizhu_75_21 doudizhu_76_13 doudizhu_78_10 doudizhu_79_20 doudizhu_81_18
    #       doudizhu_82_12 doudizhu_83_11 doudizhu_86_24 doudizhu_91_7 doudizhu_92_14 doudizhu_95_14
    #       doudizhu_96_11 doudizhu_96_18 doudizhu_96_19 doudizhu_97_18 doudizhu_97_21 doudizhu_98_12
    #       doudizhu_98_15 doudizhu_98_21 test_pc_screenshot_400 test_pc_screenshot_405 test_pc_screenshot_402
    # 有问题：
    #       doudizhu_33_22 自己手牌区域多识别个2  已修复
    #       doudizhu_74_11 底牌区域多识别出5   已修复
    #       doudizhu_85_17 自己手牌区域多识别个J  已修复
    #       doudizhu_90_18 自己打出的牌，多识别个3
    "image_path": os.path.join(PROJECT_ROOT, "rpa_service_app", "game_hall", "screenshots", "test_pc_screenshot_604.jpg"),
    "device_id": "QOIJNZSCEAUC75Z5",  # 默认使用 QOIJNZSCEAUC75Z5（2027x960 大屏）   RFCX60B0LBN  10AD952G9H000G2
    "screen_width": 2027,  #
    "screen_height": 960,
    # 默认Y值边界（fallback用）
    "bottom_cards_y_end": None,
    "player_play_y_end": None,
    "self_play_y_end": None,
}
#  分辨率 2080 * 960 三星小屏 RFCX60B0LBN
#  分辨率 2027 * 960 红米 QOIJNZSCEAUC75Z5
#  分辨率 2123 * 960 vivo 10AD952G9H000G2


def upload_image_to_file_server(image_path: str) -> str:
    """将本地图片路径转换为文件服务器 URL

    如果图片在 screenshots 目录下，直接通过路径映射转为 URL（无需上传，
    因为文件服务器已 serve 该目录）。
    如果图片不在 screenshots 目录下，尝试 PUT 上传到文件服务器。
    """
    # 优先：路径映射（图片在 screenshots 目录下时无需上传）
    url = _local_path_to_url(image_path)
    if url:
        print("[OK] 路径映射成功: {} -> {}".format(image_path, url))
        return url

    # 备选：PUT 上传（图片不在 screenshots 目录下）
    file_server_url = _load_file_server_url()
    if not file_server_url:
        print("[WARN] screenshot_file_server_url 未配置，使用本地路径")
        return image_path

    try:
        import requests

        filename = os.path.basename(image_path)
        upload_url = "{}/{}".format(file_server_url.rstrip("/"), filename)

        with open(image_path, "rb") as f:
            resp = requests.put(upload_url, data=f.read(), timeout=10)

        if resp.status_code in (200, 201):
            print("[OK] 图片上传成功: {}".format(upload_url))
            return upload_url
        else:
            print("[WARN] 上传失败 (HTTP {}): {}".format(resp.status_code, resp.text[:200]))
            return image_path

    except Exception as e:
        print("[WARN] 上传异常: {}".format(e))
        return image_path


def test_classifier(image_path: str, screen_width: int = 2080, screen_height: int = 960,
                    bottom_cards_y_end: float = None, player_play_y_end: float = None,
                    self_play_y_end: float = None, center_x: float = None):
    """主测试函数：识别接口 → 5区域分类 → 打印结果"""

    print("=" * 60)
    print("测试：识别接口 + 5区域牌面分类")
    print("=" * 60)
    print("图片路径: {}".format(image_path))
    print("屏幕参数: {}x{}".format(screen_width, screen_height))

    # 1. 检查图片文件
    if not os.path.isfile(image_path):
        print("[FAIL] 图片文件不存在: {}".format(image_path))
        return

    # 2. 上传图片获取 URL
    print("\n--- Step 1: 上传图片 ---")
    screenshot_url = upload_image_to_file_server(image_path)
    print("图片 URL: {}".format(screenshot_url))

    # 3. 调用识别接口
    print("\n--- Step 2: 调用识别接口 ---")
    api_url = _load_card_recognition_api_url()
    if not api_url:
        print("[FAIL] card_recognition_api_url 未配置，无法调用识别接口")
        print("   请在 rpa_service_config.json 中配置 card_recognition_api_url")
        return

    print("识别接口 URL: {}".format(api_url))
    recognition_result = call_card_recognition_api(screenshot_url)

    if not recognition_result.get("ok"):
        print("[FAIL] 识别接口调用失败: {}".format(recognition_result.get("error", "unknown")))
        return

    cards = recognition_result.get("cards", [])
    objects = recognition_result.get("objects", [])
    print("识别成功！共识别 {} 张牌".format(len(cards)))
    print("牌面列表: {}".format(cards))

    # 4. 5区域分类
    print("\n--- Step 3: 5区域牌面分类 ---")
    classifier = DoudizhuCardClassifier(
        screen_width=screen_width,
        screen_height=screen_height,
        bottom_cards_y_end=bottom_cards_y_end,
        player_play_y_end=player_play_y_end,
        self_play_y_end=self_play_y_end,
        center_x=center_x,
    )

    # 打印区域边界
    classifier.print_debug_info()

    # 分类
    classified = classifier.classify_cards_by_region(objects)

    # 5. 打印分类结果
    print("\n--- Step 4: 分类结果 ---")
    total_classified = 0
    for region_name, card_list in classified.items():
        labels = [c["label"] for c in card_list]
        count = len(labels)
        total_classified += count
        if count > 0:
            print("  {} ({:>2}张): {}".format(region_name, count, labels))
        else:
            print("  {} ({:>2}张): （无）".format(region_name, count))

    print("\n--- 汇总 ---")
    print("识别接口原始牌数: {}".format(len(cards)))
    print("分类后总牌数:     {}".format(total_classified))
    print("匹配: {}".format("[OK] 一致" if total_classified == len(cards) else "[WARN] 不一致"))

    # 6. 详细坐标信息（用于调试）
    print("\n--- 详细坐标信息 ---")
    for region_name, card_list in classified.items():
        if card_list:
            print("  [{}]".format(region_name))
            for card in card_list:
                print("    {} @ ({:.0f}, {:.0f}) size ({:.0f}x{:.0f})".format(
                    card["label"], card["center"][0], card["center"][1],
                    card["shape"][0], card["shape"][1]))



if __name__ == "__main__":
    # screenshot_url = "http://192.168.58.27:8000/doudizhu_1_5.jpg"
    # call_card_recognition_api(screenshot_url)

    # 命令行参数: [图片路径] [设备ID] [屏幕宽度] [屏幕高度]
    #             argv[1]     argv[2]    argv[3]      argv[4]
    image_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_CONFIG["image_path"]
    device_id = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_CONFIG.get("device_id", "")
    screen_width = int(sys.argv[3]) if len(sys.argv) > 3 else DEFAULT_CONFIG["screen_width"]
    screen_height = int(sys.argv[4]) if len(sys.argv) > 4 else DEFAULT_CONFIG["screen_height"]

    # 优先从设备配置表加载参数
    device_config = get_classifier_config_for_device(device_id) if device_id else None

    if device_config:
        print(">>> 使用设备配置: {} ({}x{})".format(
            device_id, device_config["screen_width"], device_config["screen_height"]))
        screen_width = device_config.get("screen_width", screen_width)
        screen_height = device_config.get("screen_height", screen_height)
        bottom_cards_y_end = device_config.get("bottom_cards_y_end")
        player_play_y_end = device_config.get("player_play_y_end")
        self_play_y_end = device_config.get("self_play_y_end")
        center_x = device_config.get("center_x")
    else:
        bottom_cards_y_end = None
        player_play_y_end = None
        self_play_y_end = None
        center_x = None
        if device_id:
            print(">>> 设备ID '{}' 不在配置表中，使用命令行参数".format(device_id))

    print("配置: image_path={}, device_id='{}', screen={}x{}".format(
        image_path, device_id, screen_width, screen_height))

    if not os.path.isfile(image_path):
        print("[FAIL] 图片文件不存在: {}".format(image_path))
        print("   请将测试图片放到该路径，或通过命令行参数指定:")
        print("   python {} <图片路径> [设备ID] [屏幕宽度] [屏幕高度]".format(sys.argv[0]))
        sys.exit(1)

    test_classifier(image_path, screen_width, screen_height,
                    bottom_cards_y_end, player_play_y_end, self_play_y_end, center_x)