# -*- coding:utf-8 -*-
# Time:4/7/25 AM11:28
# Author:秋田
# FileName:pattern_test_case.py
# SoftWare:PyCharm
import re

text = '你要好好加油'

try:
    pattern = re.compile(text)
except re.error:
    pattern = None

print(pattern.search(text))

pattern = re.compile(".*输入你的手机号码.*")

print(pattern.search(text))



from typing import List, Optional
import logging

logger = logging.getLogger(__name__)
