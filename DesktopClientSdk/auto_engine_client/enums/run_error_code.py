from enum import IntEnum


class CloudEngineDefine(IntEnum):
    ERROR_WATCH_DOG_TIMEOUT = 100
    # 方法执行中
    ERROR_METHOD_HAS_DOING = -100
    ERROR_METHOD_DONE_ERROR = -101
