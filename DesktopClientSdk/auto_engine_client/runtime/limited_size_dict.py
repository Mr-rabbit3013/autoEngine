import threading
from collections import deque
from collections.abc import Mapping, MutableMapping
from contextlib import contextmanager
from typing import Any, Dict, Iterable, Iterator, Tuple


class LimitedSizeDict(MutableMapping):
    """
    线程安全的定长字典。内部维护一个原生 dict，确保可与 Cython 代码直接交互。
    """

    def __init__(self, maxlen: int = 1000):
        self.maxlen = max(1, int(maxlen))
        self._lock = threading.RLock()
        self._store: Dict[Any, Any] = {}
        self._order = deque()  # FIFO 队列，记录写入顺序

    # --- 基础映射接口 ---
    def __getitem__(self, key: Any) -> Any:
        with self._lock:
            return self._store[key]

    def __setitem__(self, key: Any, value: Any) -> None:
        with self._lock:
            if key in self._store:
                try:
                    self._order.remove(key)
                except ValueError:
                    pass
            elif len(self._store) >= self.maxlen and self._order:
                oldest = self._order.popleft()
                self._store.pop(oldest, None)
            self._store[key] = value
            self._order.append(key)

    def __delitem__(self, key: Any) -> None:
        with self._lock:
            if key not in self._store:
                raise KeyError(key)
            self._store.pop(key, None)
            try:
                self._order.remove(key)
            except ValueError:
                pass

    def __len__(self) -> int:
        with self._lock:
            return len(self._store)

    def __iter__(self) -> Iterator[Any]:
        with self._lock:
            return iter(list(self._store.keys()))

    def __contains__(self, key: object) -> bool:
        with self._lock:
            return key in self._store

    def clear(self) -> None:
        with self._lock:
            self._store.clear()
            self._order.clear()

    # --- 辅助方法 ---
    def get(self, key: Any, default: Any = None) -> Any:
        with self._lock:
            return self._store.get(key, default)

    def pop(self, key: Any, default: Any = None) -> Any:
        with self._lock:
            if key in self._store:
                value = self._store.pop(key)
                try:
                    self._order.remove(key)
                except ValueError:
                    pass
                return value
            if default is not None:
                return default
            raise KeyError(key)

    def update(self, *args, **kwargs: Any) -> None:
        items: Iterable[Tuple[Any, Any]]
        if args:
            if len(args) > 1:
                raise TypeError("update expected at most 1 arguments")
            mapping = args[0]
            if isinstance(mapping, Mapping):
                items = mapping.items()
            else:
                items = mapping
        else:
            items = []
        for key, value in items:
            self[key] = value
        for key, value in kwargs.items():
            self[key] = value

    def keys(self):
        with self._lock:
            return list(self._store.keys())

    def values(self):
        with self._lock:
            return list(self._store.values())

    def items(self):
        with self._lock:
            return list(self._store.items())

    # --- 与 Cython 交互 ---
    @contextmanager
    def borrow_builtin_dict(self):
        """
        暴露内部原生 dict，供 Cython 层直接读写。
        上下文退出时会恢复顺序并应用容量限制。
        """
        with self._lock:
            yield self._store
            self._order = deque(self._store.keys())
            while len(self._store) > self.maxlen and self._order:
                oldest = self._order.popleft()
                self._store.pop(oldest, None)


if __name__ == '__main__':
    limited_dict = LimitedSizeDict(maxlen=3)
    limited_dict.update({"a": 1, "b": 2, "c": 3})
    print(len(limited_dict))
    limited_dict["d"] = 4
    print(limited_dict.keys())
