# -*- coding:utf-8 -*-
# Time:3/13/25 PM4:12
# Author:秋田
# FileName:context_test.py
# SoftWare:PyCharm
from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context

cloud_rpa_context.append_locals('normal', "normal")

print(cloud_rpa_context.normal)

cloud_rpa_context.append_locals('protected', "protected", True)

print(cloud_rpa_context.protected)

cloud_rpa_context.protected = 'whatever'

print(cloud_rpa_context.protected)
