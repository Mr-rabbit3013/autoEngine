# -*- coding:utf-8 -*-
# Time:2/20/25 PM2:54
# Author:秋田
# FileName:cloud_engine_wm_dumps.py
# SoftWare:PyCharm

# SoftWare:PyCharm
import json
import time

from app_configs import *
from engine_api.automator.uiautomation import *
from engine_core.app import async_main_with_websocket
from engine_core import finish_script

# WebSocket 配置：需先启动 tests/src/wy_robot_websocket.py
WS_URL = "ws://127.0.0.1:8765"

if __name__ == '__main__':
    try:

        async_main_with_websocket(targetId="Bzgx1CiP8p", ws_url=WS_URL)

        # main()
        open_url("https://www.taobao.com/")

        point_array = [(300, 200), (300, 400), (500, 600)]  # 拖动路径
        steps = 20  # 总步数
        drag_by_points(point_array, steps)

        # print(dump())
        #
        # dump()
        #
        # selector = By.text_contains('搜索')
        #
        # print(get_property(selector, 'visibleBounds'))




        time.sleep(10)
    except BaseException as e:
        print(e)
    finally:
        finish_script(json.dumps(
            {
                'SIRIUS': {
                    'completionProgress': 0,
                    'msg': '败了',
                    'taskStatus': False
                },
            }
        ))
