# -*- coding:utf-8 -*-
from __future__ import annotations

from functools import wraps

from engine_core.engine_route.route_step_exceptions import RouteStepError


def cloud_rpa_init_step_config(app_input=None, app_args=None):
    """
    开源版本空实现：保留装饰器接口，不注入任何逻辑。
    """

    def decorator(func=None):
        @wraps(func)
        def wrapper(*args, **kwargs):
            return func(*args, **kwargs)

        return wrapper

    return decorator


def cloud_rpa_step_call(
    error_callback=None,
    error_done_step_route=None,
    raise_step_exception: RouteStepError | None = None,
    func_error_replay_time=3,
    is_error_will_reload_route=True,
):
    """
    开源版本空实现：保留装饰器接口，不注入任何逻辑。
    """

    def decorator(func=None):
        @wraps(func)
        def wrapper(*args, **kwargs):
            return func(*args, **kwargs)

        return wrapper

    return decorator
