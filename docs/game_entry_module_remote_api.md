# GameEntryModule 远程调用接口文档

> **远程对象类**: `GameEntryRemoteObject`
> **包路径**: `rpa_service_app.game_hall.game_entry_remote_object`
> **模块路径**: `rpa_service_app.game_hall.game_entry_module`

---

## 1. enter_game_hall — 进入棋牌游戏对局

**功能**: 启动手机 App 并进入棋牌游戏对局，执行完整流程：启动应用 → 点击"我的游戏" → 点击"开始玩" → 关闭弹窗 → 点击"经典场" → 点击"rpa测试"

**参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| device_id | str | 是 | 设备 ID，用于截图按设备分目录 |
| match_id | str | 否 | 对局 ID，体现在截图文件名中 |
| session_id | str | 否 | 会话 ID |
| game_id | str | 否 | 游戏 ID |
| current_hand | list[str] | 否 | 当前手牌，如 `["3","4","5","K","A","2","L","B"]`，传入时自动初始化记牌器 |
| mock_mode | bool | 否 | 是否 mock 模式，默认 True |

**返回值**: JSON 字符串
- 成功: `{"code": 0, "message": "ok", "data": {}}`
- 失败: `{"code": 非0, "message": "错误说明", "data": {"step": "失败步骤"}}`

**远程调用示例**:

```python
# 方式1: 通过 GameEntryRemoteObject (RemoteObject 模式)
class MyGameEntry(RemoteObject):
    def __init__(self):
        self.cls_name = 'GameEntryRemoteObject'
        self.package_name = 'rpa_service_app.game_hall.game_entry_remote_object'
        super().__init__(self.package_name, self.cls_name)

    @called_remote_function
    def enter_game_hall(self, device_id, match_id): return

obj = MyGameEntry()
# 基本调用
result = obj.enter_game_hall('device_001', 'match_a3f9b21c')
# 不传 match_id
result = obj.enter_game_hall('device_001', '')

# 方式2: 通过 invoke_native_method 直接调用
invoke_native_method(
    className='game_hall.game_entry_module',
    methodName='enter_game_hall',
    parameterTypes=['str'],
    params=[json.dumps({
        "device_id": "device_001",
        "match_id": "match_a3f9b21c",
        "current_hand": ["3","4","5","K","A","2","L","B"]
    })]
)
```

---

## 2. close_game_app — 关闭棋牌游戏应用

**功能**: 关闭棋牌游戏应用（package_name 从 `rpa_service_config.json` 读取）

**参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| device_id | str | 是 | 设备 ID，用于截图按设备分目录 |
| match_id | str | 否 | 对局 ID，体现在截图文件名中 |

**返回值**: JSON 字符串
- 成功: `{"code": 0, "message": "ok", "data": {}}`
- 失败: `{"code": 2001, "message": "关闭应用失败", "data": {"step": "close_app"}}`

**远程调用示例**:

```python
# 方式1: RemoteObject 模式
obj = MyGameEntry()
result = obj.close_game_app('device_001', 'match_a3f9b21c')
# 不传 match_id
result = obj.close_game_app('device_001', '')

# 方式2: invoke_native_method
invoke_native_method(
    className='game_hall.game_entry_module',
    methodName='close_game_app',
    parameterTypes=['str', 'str'],
    params=['device_001', 'match_a3f9b21c']
)
```

---

## 3. start_next_round — 开始下一局

**功能**: 开始下一局，支持三种场景按优先级匹配：
1. 游戏中途退出后 → 识别并点击"继续游戏"
2. 斗地主主页面 → 识别并点击"快速开始"
3. 打完一局后 → 识别并点击"准备"

**参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| device_id | str | 是 | 设备 ID，用于截图按设备分目录 |
| match_id | str | 否 | 对局 ID，体现在截图文件名中 |

**返回值**: JSON 字符串
- 成功: `{"code": 0, "message": "ok", "data": {"action": "继续游戏"/"快速开始"/"准备"}}`
- 失败: `{"code": 5004, "message": "未找到按钮", "data": {"step": "find_next_round_button"}}`

**远程调用示例**:

```python
# 方式1: RemoteObject 模式
obj = MyGameEntry()
result = obj.start_next_round('device_001', 'match_a3f9b21c')

# 方式2: invoke_native_method
invoke_native_method(
    className='game_hall.game_entry_module',
    methodName='start_next_round',
    parameterTypes=['str', 'str'],
    params=['device_001', 'match_a3f9b21c']
)
```

---

## 4. ready_game — 初始化对局（开始下一局 + 叫地主）

**功能**: 初始化对局，按 `init_actions` 中 step 顺序执行：
- step=1, command=`Btn_Ready` → 开始下一局
- step=2, command=`Btn_CallLord` → 叫地主；command=`Btn_Pass` → 不叫地主
- step=3, command=`Btn_Double` → 加倍（暂不支持，跳过）

**参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| device_id | str | 是 | 设备 ID |
| match_id | str | 否 | 对局 ID |
| init_actions | list | 是 | 初始化动作列表 |

**init_actions 格式**:
```json
[
    {"step": 1, "command": "Btn_Ready", "cards": [], "purpose": "主角准备就绪"},
    {"step": 2, "command": "Btn_CallLord", "cards": [], "purpose": "主角叫地主"},
    {"step": 3, "command": "Btn_Double", "cards": [], "purpose": "主角加倍"}
]
```

**返回值**: JSON 字符串
- 成功: `{"code": 0, "message": "ok", "data": {"actions": [...]}}`
- 失败: `{"code": 非0, "message": "错误说明", "data": {"step": "失败步骤"}}`

**远程调用示例**:

```python
# 方式1: RemoteObject 模式
obj = MyGameEntry()
# 叫地主
result = obj.ready_game('call', 'device_001', 'match_a3f9b21c')
# 不叫地主
result = obj.ready_game('pass', 'device_001', 'match_a3f9b21c')

# 方式2: invoke_native_method（完整 init_actions）
invoke_native_method(
    className='game_hall.game_entry_module',
    methodName='ready_game',
    parameterTypes=['str'],
    params=[json.dumps({
        "device_id": "device_001",
        "match_id": "match_a3f9b21c",
        "init_actions": [
            {"step": 1, "command": "Btn_Ready", "cards": []},
            {"step": 2, "command": "Btn_CallLord", "cards": []}
        ]
    })]
)
```

---

## 5. detect_game_perception — 游戏感知检测

**功能**: 每次心跳 tick 调用，单次 OCR 扫描检测当前游戏状态，按优先级判断：

1. 匹配到"点击取消托管" → 托管状态，自动取消托管 → 返回 `EVENT_GAME_HOSTED`
2. 匹配到"出牌"或"提示" → 轮到我出牌 → 截图+识别 → 返回 `EVENT_GAME_TURN_START`（识别成功）或 `EVENT_GAME_RECOGNITION_ERROR`（识别异常）
3. 匹配到"继续游戏" → 牌局结束 → 返回 `EVENT_GAME_OVER`
4. 以上都未找到 → 返回 `None`

**参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| device_id | str | 是 | 设备 ID |
| match_id | str | 否 | 对局 ID |

**返回值**: JSON 字符串（感知事件字典或 `null`）
- 轮到我出牌: `{"resId": "EVENT_GAME_TURN_START", "text": "{\"event_type\":\"EVENT_GAME_TURN_START\",\"cards\":[\"3\",\"4\",...],\"screenshot_url\":\"...\"}"}`
- 识别异常: `{"resId": "EVENT_GAME_RECOGNITION_ERROR", "text": "{\"event_type\":\"EVENT_GAME_RECOGNITION_ERROR\",\"error\":\"...\"}"}`
- 牌局结束: `{"resId": "EVENT_GAME_OVER", "text": "{\"event_type\":\"EVENT_GAME_OVER\",\"screenshot_url\":\"...\"}"}`
- 托管: `{"resId": "EVENT_GAME_HOSTED", "text": "{\"event_type\":\"EVENT_GAME_HOSTED\",...}"}`
- 无事件: `null`

**远程调用示例**:

```python
# 方式1: RemoteObject 模式
obj = MyGameEntry()
result = obj.detect_game_perception('device_001', 'match_a3f9b21c')
# result 为 JSON 字符串，需 json.loads 解析
event = json.loads(result)
if event and event.get("resId") == "EVENT_GAME_TURN_START":
    data = json.loads(event["text"])
    cards = data["cards"]

# 方式2: invoke_native_method
invoke_native_method(
    className='game_hall.game_entry_module',
    methodName='detect_game_perception',
    parameterTypes=['str', 'str'],
    params=['device_001', 'match_a3f9b21c']
)
```

---

## 6. detect_hosted_perception — 托管感知检测

**功能**: 独立检测是否处于托管状态，识别"点击取消托管"后自动取消托管并上抛结果

**参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| device_id | str | 是 | 设备 ID |
| match_id | str | 否 | 对局 ID |

**返回值**: JSON 字符串（感知事件字典或 `null`）
- 托管检测到: `{"resId": "EVENT_GAME_HOSTED", "text": "{\"event_type\":\"EVENT_GAME_HOSTED\",\"hosted_status\":\"cancelled\",...}"}`
- 未检测到: `null`

> **注意**: 此方法可独立调用。在 `detect_game_perception` 中已合并为单次 OCR，不再调用此方法，而是直接调用内部 `_handle_hosted_cancel` 省去首次 OCR。

**远程调用示例**:

```python
# 方式1: RemoteObject 模式
obj = MyGameEntry()
result = obj.detect_hosted_perception('device_001', 'match_a3f9b21c')

# 方式2: invoke_native_method
invoke_native_method(
    className='game_hall.game_entry_module',
    methodName='detect_hosted_perception',
    parameterTypes=['str', 'str'],
    params=['device_001', 'match_a3f9b21c']
)
```

---

## 7. call_card_recognition_api — 调用牌面识别接口

**功能**: 调用外部牌面识别 API，识别截图中的扑克牌

**识别接口协议**:
- 请求: `POST http://192.168.102.144:9000/detect/doudizhu`
- Body: `{"uuid": "请求id", "img": "图片地址(URL)"}`
- 返回: `{"uuid": "请求id", "objects": [{"label": "7", "coordinate": [x, y], "shape": [w, h]}, ...]}`

**参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| screenshot_url | str | 是 | 截图的网络地址（ws:// 或 http:// URL） |
| device_id | str | 否 | 设备 ID（用于日志追踪） |

**返回值**: JSON 字符串
- 识别成功: `{"ok": true, "cards": ["3","4","5","K","A","2","L","B"], "objects": [...]}`
- 识别失败: `{"ok": false, "error": "错误描述"}`

**远程调用示例**:

```python
# 方式1: RemoteObject 模式
obj = MyGameEntry()
result = obj.call_card_recognition_api('ws://192.168.58.27:8765/files/xxx.png', 'device_001')
data = json.loads(result)
if data.get("ok"):
    cards = data["cards"]

# 方式2: invoke_native_method
invoke_native_method(
    className='game_hall.game_entry_module',
    methodName='call_card_recognition_api',
    parameterTypes=['str', 'str'],
    params=['ws://192.168.58.27:8765/files/xxx.png', 'device_001']
)
```

---

## 8. execute_scene_action — 执行场景动作（出牌/不出）

**功能**: 阶段4主入口，Worker 通过 `invoke_native_method` 调用，根据动作类型执行出牌或不出

**动作类型**:
- `play`: 出牌 — 解析牌面 → 点击牌 → 点击出牌按钮 → 验证结果
- `pass`: 不出 — OCR 检测并点击"不出"按钮

**参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| action_payload_json | str (JSON) | 是 | JSON 字符串，包含动作类型和牌面数据 |

**action_payload_json 格式**:
```json
{
    "action": "play",
    "cards": "3,3,4",
    "device_id": "device_001",
    "match_id": "match_xxx"
}
```

**返回值**: JSON 字符串
- 出牌成功: `{"code": 0, "message": "ok", "data": {"action": "play", "cards": "3,3,4", ...}}`
- 不出成功: `{"code": 0, "message": "ok", "data": {"action": "pass", ...}}`
- 失败: `{"code": 非0, "message": "错误说明", "data": {"step": "失败步骤", ...}}`

**远程调用示例**:

```python
# 方式1: RemoteObject 模式
obj = MyGameEntry()

# 出牌
result = obj.execute_scene_action(json.dumps({
    "action": "play",
    "cards": "3,3,4",
    "device_id": "device_001",
    "match_id": "match_xxx"
}))

# 不出
result = obj.execute_scene_action(json.dumps({
    "action": "pass",
    "device_id": "device_001",
    "match_id": "match_xxx"
}))

# 方式2: invoke_native_method
invoke_native_method(
    className='game_hall.game_entry_module',
    methodName='execute_scene_action',
    parameterTypes=['str'],
    params=[json.dumps({
        "action": "play",
        "cards": "3,3,4",
        "device_id": "device_001",
        "match_id": "match_xxx"
    })]
)
```

---

## 9. enable_hosting — 开启托管

**功能**: 开启托管功能，前提是已经进入对局游戏中。OCR 查找"菜单"并点击，再查找"托管"并点击。

> **注意**: 此函数在 `game_entry_module` 中已导出，但未暴露在 `GameEntryRemoteObject` 中，需通过 `invoke_native_method` 直接调用模块函数。

**参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| device_id | str | 是 | 设备 ID |
| match_id | str | 否 | 对局 ID |

**返回值**: JSON 字符串
- 成功: `{"code": 0, "message": "ok", "data": {}}`
- 失败: `{"code": 3001/3002, "message": "错误说明", "data": {"step": "失败步骤"}}`

**远程调用示例**:

```python
# 通过 invoke_native_method 直接调用
invoke_native_method(
    className='game_hall.game_entry_module',
    methodName='enable_hosting',
    parameterTypes=['str', 'str'],
    params=['device_001', 'match_a3f9b21c']
)
```

---

## 10. bid_landlord — 叫地主/不叫地主

**功能**: 叫地主或不叫地主，前提是已经进入对局游戏中。支持多轮检测直到出现"加倍"/"不加倍"退出。

> **注意**: 此函数在 `game_entry_module` 中已导出，但未暴露在 `GameEntryRemoteObject` 中（通过 `ready_game` 间接调用），需通过 `invoke_native_method` 直接调用。

**参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| action | str | 是 | `"call"` 叫地主，`"pass"` 不叫地主 |
| device_id | str | 是 | 设备 ID |
| match_id | str | 否 | 对局 ID |

**返回值**: JSON 字符串
- 成功: `{"code": 0, "message": "ok", "data": {"action": "call"/"pass"}}`
- 失败: `{"code": 4999, "message": "执行异常", "data": null}`

**远程调用示例**:

```python
# 叫地主
invoke_native_method(
    className='game_hall.game_entry_module',
    methodName='bid_landlord',
    parameterTypes=['str', 'str', 'str'],
    params=['call', 'device_001', 'match_a3f9b21c']
)

# 不叫地主
invoke_native_method(
    className='game_hall.game_entry_module',
    methodName='bid_landlord',
    parameterTypes=['str', 'str', 'str'],
    params=['pass', 'device_001', 'match_a3f9b21c']
)
```

---

## 附录：RemoteObject 客户端定义模板

```python
from auto_engine_client.clients.remote_object import RemoteObject, called_remote_function
import json

class MyGameEntry(RemoteObject):
    def __init__(self):
        self.cls_name = 'GameEntryRemoteObject'
        self.package_name = 'rpa_service_app.game_hall.game_entry_remote_object'
        super().__init__(self.package_name, self.cls_name)

    @called_remote_function
    def enter_game_hall(self, device_id, match_id): return

    @called_remote_function
    def close_game_app(self, device_id, match_id): return

    @called_remote_function
    def start_next_round(self, device_id, match_id): return

    @called_remote_function
    def ready_game(self, action, device_id, match_id): return

    @called_remote_function
    def detect_game_perception(self, device_id, match_id): return

    @called_remote_function
    def detect_hosted_perception(self, device_id, match_id): return

    @called_remote_function
    def call_card_recognition_api(self, screenshot_url, device_id): return

    @called_remote_function
    def execute_scene_action(self, action_payload_json): return
```

---

## 附录：牌面编码规则

| 编码 | 牌面 |
|------|------|
| 3~9 | 数字 3~9 |
| X | 10 |
| J | J |
| Q | Q |
| K | K |
| A | A |
| 2 | 2 |
| L | 小王 |
| B | 大王 |

---

## 附录：错误码对照表

| 错误码 | 函数 | 阶段 | 说明 |
|--------|------|------|------|
| 1001 | enter_game_hall | 阶段1 | 启动应用失败 |
| 1002 | enter_game_hall | 阶段1 | 未找到"我的游戏" |
| 1003 | enter_game_hall | 阶段1 | 未找到"开始玩" |
| 1004 | enter_game_hall | 阶段1 | 未找到"经典场" |
| 1005 | enter_game_hall | 阶段1 | 未找到"rpa测试" |
| 1999 | enter_game_hall | 阶段1 | 执行异常 |
| 2001 | close_game_app | - | 关闭应用失败 |
| 2999 | close_game_app | - | 执行异常 |
| 3001 | enable_hosting | - | 未找到"菜单" |
| 3002 | enable_hosting | - | 未找到"托管" |
| 3999 | enable_hosting | - | 执行异常 |
| 4999 | bid_landlord | 阶段2 | 执行异常 |
| 5001 | start_next_round | 阶段2 | 找到"继续游戏"但点击失败 |
| 5002 | start_next_round | 阶段2 | 找到"快速开始"但点击失败 |
| 5003 | start_next_round | 阶段2 | 找到"准备"但点击失败 |
| 5004 | start_next_round | 阶段2 | 未找到任何按钮 |
| 5999 | start_next_round | 阶段2 | 执行异常 |
| 6999 | ready_game | 阶段2 | 执行异常 |
| 8001 | execute_scene_action | 阶段4 | JSON 解析失败 |
| 8002 | execute_scene_action | 阶段4 | 未知动作类型 |
| 8101 | execute_scene_action | 阶段4 | 未找到"不出"按钮 |
| 8199 | execute_scene_action | 阶段4 | 不出执行异常 |
| 8201 | execute_scene_action | 阶段4 | 出牌缺少 cards 参数 |
| 8202 | execute_scene_action | 阶段4 | 手牌坐标为空 |
| 8203 | execute_scene_action | 阶段4 | Appium driver 未安装 |
| 8204 | execute_scene_action | 阶段4 | 未找到"出牌"按钮 |
| 8205 | execute_scene_action | 阶段4 | 出牌失败（按钮仍存在） |
| 8206 | execute_scene_action | 阶段4 | 出牌验证失败 |
| 8299 | execute_scene_action | 阶段4 | 出牌执行异常 |