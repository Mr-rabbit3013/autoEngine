#!/usr/bin/env python
# -*- coding: utf-8 -*-
# @Author: sephyioth
# @Date: 2024/7/14
# @Last Modified by:  sephyioth
# @Last Modified time: 2024/7/14
# @File: by_selector.py
import re
from typing import List, Optional, Pattern


class BySelector:
    def __init__(self):
        self.mClazz: Optional[Pattern] = None
        self.mDesc: Optional[Pattern] = None
        self.mPkg: Optional[Pattern] = None
        self.mRes: Optional[Pattern] = None
        self.mXpath: Optional[Pattern] = None
        self.mText: Optional[Pattern] = None
        self.mChecked: Optional[bool] = None
        self.mCheckable: Optional[bool] = None
        self.mClickable: Optional[bool] = None
        self.mEnabled: Optional[bool] = None
        self.mFocused: Optional[bool] = None
        self.mFocusable: Optional[bool] = None
        self.mLongClickable: Optional[bool] = None
        self.mScrollable: Optional[bool] = None
        self.mSelected: Optional[bool] = None
        self.mIndex: Optional[int] = None
        self.mMinDepth: Optional[int] = None
        self.mMaxDepth: Optional[int] = None
        self.mTag: Optional[int] = None
        self.mUiObject: Optional[object] = None

        self.mChildSelectors: List['BySelector'] = []

    def __str__(self) -> str:
        builder = ["BySelector["]
        if self.mClazz is not None:
            builder.append(f"CLASS='{self.mClazz}', ")
        if self.mXpath is not None:
            builder.append(f"XPATH='{self.mXpath}', ")
        if self.mDesc is not None:
            builder.append(f"DESC='{self.mDesc}', ")
        if self.mPkg is not None:
            builder.append(f"PKG='{self.mPkg}', ")
        if self.mRes is not None:
            builder.append(f"RES='{self.mRes}', ")
        if self.mText is not None:
            builder.append(f"TEXT='{self.mText}', ")
        if self.mChecked is not None:
            builder.append(f"CHECKED='{self.mChecked}', ")
        if self.mCheckable is not None:
            builder.append(f"CHECKABLE='{self.mCheckable}', ")
        if self.mClickable is not None:
            builder.append(f"CLICKABLE='{self.mClickable}', ")
        if self.mEnabled is not None:
            builder.append(f"ENABLED='{self.mEnabled}', ")
        if self.mFocused is not None:
            builder.append(f"FOCUSED='{self.mFocused}', ")
        if self.mFocusable is not None:
            builder.append(f"FOCUSABLE='{self.mFocusable}', ")
        if self.mLongClickable is not None:
            builder.append(f"LONGCLICKABLE='{self.mLongClickable}', ")
        if self.mScrollable is not None:
            builder.append(f"SCROLLABLE='{self.mScrollable}', ")
        if self.mSelected is not None:
            builder.append(f"SELECTED='{self.mSelected}', ")
        if self.mTag is not None:
            builder.append(f"TAG='{self.mTag}', ")
        for child_selector in self.mChildSelectors:
            builder.append(f"CHILD='{child_selector.__str__()[11:]}, ")

        # Remove the last comma and space
        if builder[-1].endswith(", "):
            builder[-1] = builder[-1][:-2]

        builder.append("]")
        return "".join(builder)

    @staticmethod
    def check_not_null(value, message):
        if value is None:
            raise ValueError(message)
        return value

    def clazz(self, class_pattern: Pattern) -> 'BySelector':
        self.check_not_null(class_pattern, "className cannot be null")
        if self.mClazz is not None:
            raise ValueError("Class selector is already defined")
        self.mClazz = class_pattern
        return self

    def tag(self, content_tag: (str, Pattern)) -> 'BySelector':
        self.check_not_null(content_tag, "contentDescription cannot be null")
        if self.mTag is not None:
            raise ValueError("Description selector is already defined")
        self.mTag = content_tag
        return self

    def tag_contains(self, substring: str) -> 'BySelector':
        self.check_not_null(substring, "substring cannot be null")
        return self.tag(re.compile(f".*{re.escape(substring)}.*"))

    def tag_starts_with(self, substring: str) -> 'BySelector':
        self.check_not_null(substring, "substring cannot be null")
        return self.tag(re.compile(f"^{re.escape(substring)}.*"))

    def tag_ends_with(self, substring: str) -> 'BySelector':
        self.check_not_null(substring, "substring cannot be null")
        return self.tag(re.compile(f".*{re.escape(substring)}$"))

    def xpath(self, xpath: Pattern) -> 'BySelector':
        self.check_not_null(xpath, "className cannot be null")
        if self.mXpath is not None:
            raise ValueError("Class selector is already defined")
        self.mXpath = xpath
        return self

    def desc_contains(self, substring: str) -> 'BySelector':
        self.check_not_null(substring, "substring cannot be null")
        return self.desc(re.compile(f".*{re.escape(substring)}.*"))

    def desc_starts_with(self, substring: str) -> 'BySelector':
        self.check_not_null(substring, "substring cannot be null")
        return self.desc(re.compile(f"^{re.escape(substring)}.*"))

    def desc_ends_with(self, substring: str) -> 'BySelector':
        self.check_not_null(substring, "substring cannot be null")
        return self.desc(re.compile(f".*{re.escape(substring)}$"))

    def desc(self, content_description_pattern: (str, Pattern)) -> 'BySelector':
        self.check_not_null(content_description_pattern, "contentDescription cannot be null")
        if self.mDesc is not None:
            raise ValueError("Description selector is already defined")
        self.mDesc = content_description_pattern
        return self

    def pkg(self, application_package: str) -> 'BySelector':
        self.check_not_null(application_package, "applicationPackage cannot be null")
        return self.pkg(re.compile(re.escape(application_package)))

    def res(self, resource_name_pattern: (str, Pattern)) -> 'BySelector':
        self.check_not_null(resource_name_pattern, "resourceName cannot be null")
        if self.mRes is not None:
            raise ValueError("Resource name selector is already defined")
        self.mRes = resource_name_pattern
        return self

    def text_contains(self, substring: str) -> 'BySelector':
        self.check_not_null(substring, "substring cannot be null")
        return self.text(re.compile(f".*{re.escape(substring)}.*"))

    def text_starts_with(self, substring: str) -> 'BySelector':
        self.check_not_null(substring, "substring cannot be null")
        return self.text(re.compile(f"^{re.escape(substring)}.*"))

    def text_ends_with(self, substring: str) -> 'BySelector':
        self.check_not_null(substring, "substring cannot be null")
        return self.text(re.compile(f".*{re.escape(substring)}$"))

    def text(self, text_value_pattern: Pattern) -> 'BySelector':
        self.check_not_null(text_value_pattern, "textValue cannot be null")
        if self.mText is not None:
            raise ValueError("Text selector is already defined")
        self.mText = text_value_pattern
        return self

    def checkable(self, is_checkable: bool) -> 'BySelector':
        if self.mCheckable is not None:
            raise ValueError("Checkable selector is already defined")
        self.mCheckable = is_checkable
        return self

    def checked(self, is_checked: bool) -> 'BySelector':
        if self.mChecked is not None:
            raise ValueError("Checked selector is already defined")
        self.mChecked = is_checked
        return self

    def clickable(self, is_clickable: bool) -> 'BySelector':
        if self.mClickable is not None:
            raise ValueError("Clickable selector is already defined")
        self.mClickable = is_clickable
        return self

    def enabled(self, is_enabled: bool) -> 'BySelector':
        if self.mEnabled is not None:
            raise ValueError("Enabled selector is already defined")
        self.mEnabled = is_enabled
        return self

    def focusable(self, is_focusable: bool) -> 'BySelector':
        if self.mFocusable is not None:
            raise ValueError("Focusable selector is already defined")
        self.mFocusable = is_focusable
        return self

    def focused(self, is_focused: bool) -> 'BySelector':
        if self.mFocused is not None:
            raise ValueError("Focused selector is already defined")
        self.mFocused = is_focused
        return self

    def long_clickable(self, is_long_clickable: bool) -> 'BySelector':
        if self.mLongClickable is not None:
            raise ValueError("Long Clickable selector is already defined")
        self.mLongClickable = is_long_clickable
        return self

    def scrollable(self, is_scrollable: bool) -> 'BySelector':
        if self.mScrollable is not None:
            raise ValueError("Scrollable selector is already defined")
        self.mScrollable = is_scrollable
        return self

    def selected(self, is_selected: bool) -> 'BySelector':
        if self.mSelected is not None:
            raise ValueError("Selected selector is already defined")
        self.mSelected = is_selected
        return self

    def index(self, index: int) -> 'BySelector':
        if index < 0:
            raise ValueError("index cannot be negative")
        if self.mIndex is not None:
            raise ValueError("Index selector is already defined")
        self.mIndex = index
        return self

    def depth(self, min_depth: int, max_depth: int) -> 'BySelector':
        if min_depth < 0 or max_depth < 0:
            raise ValueError("min and max cannot be negative")
        if self.mMinDepth is not None:
            raise ValueError("Minimum Depth selector is already defined")
        if self.mMaxDepth is not None:
            raise ValueError("Maximum Depth selector is already defined")
        self.mMinDepth = min_depth
        self.mMaxDepth = max_depth
        return self

    def min_depth(self, min_depth: int) -> 'BySelector':
        if min_depth < 0:
            raise ValueError("min cannot be negative")
        if self.mMinDepth is not None:
            raise ValueError("Depth selector is already defined")
        self.mMinDepth = min_depth
        return self

    def max_depth(self, max_depth: int) -> 'BySelector':
        if max_depth < 0:
            raise ValueError("max cannot be negative")
        if self.mMaxDepth is not None:
            raise ValueError("Depth selector is already defined")
        self.mMaxDepth = max_depth
        return self

    def has_child(self, child_selector: 'BySelector') -> 'BySelector':
        self.check_not_null(child_selector, "childSelector cannot be null")
        return self.has_descendant(child_selector, 1)

    def has_descendant(self, descendant_selector: 'BySelector', max_depth: int) -> 'BySelector':
        self.check_not_null(descendant_selector, "descendantSelector cannot be null")
        descendant_selector.mMaxDepth = max_depth
        self.mChildSelectors.append(descendant_selector)
        return self

    def copy(self, original):
        pass


if __name__ == '__main__':
    pass
