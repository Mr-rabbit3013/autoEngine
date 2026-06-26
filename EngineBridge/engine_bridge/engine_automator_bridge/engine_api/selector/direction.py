from enum import Enum


class Direction(Enum):
    LEFT = "LEFT"
    RIGHT = "RIGHT"
    UP = "UP"
    DOWN = "DOWN"

    # java的类型转换
    java_cls_name = "com.cloud.engine.core.Direction"

    def __str__(self):
        return self.name
