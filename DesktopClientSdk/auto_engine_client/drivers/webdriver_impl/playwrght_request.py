# -*- coding:utf-8 -*-
# Time:6/12/25 PM2:43
# Author:秋田
# FileName:playwrght_request.py
# SoftWare:PyCharm
from typing import Optional, Literal, Union, Dict, Any

from playwright.sync_api import Page


class PlaywrightRequest:
    def __init__(self, page: Optional[Page] = None):
        if page:
            self.page = page
            self._manage_browser = False
        else:
            raise ValueError("初始化异常")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        pass

    def request(self,
                method: Literal['GET', 'POST', 'PUT', 'DELETE', 'PATCH'],
                url: str,
                data: Optional[Union[Dict[str, Any], str]] = None,
                params: Optional[Dict[str, Any]] = None,
                headers: Optional[Dict[str, str]] = None,
                timeout: Optional[float] = None) -> Dict[str, Any]:
        """
        发送 HTTP 请求并返回响应内容、状态码和头信息

        :param method: HTTP 方法 ('GET', 'POST', 'PUT', 'DELETE', 'PATCH')
        :param url: 请求的 URL
        :param data: 请求体数据 (可选，用于 POST, PUT, PATCH)
        :param params: URL 参数 (可选，主要用于 GET)
        :param headers: 请求头 (可选)
        :param timeout: 请求超时时间（秒）(可选)
        :return: 包含响应内容、状态码和头信息的字典
        """
        request_kwargs = {
            "url": url,
            "headers": headers,
            "timeout": timeout * 1000 if timeout else None  # Playwright 使用毫秒
        }

        if method in ['POST', 'PUT', 'PATCH']:
            request_kwargs['data'] = data
        if params:
            request_kwargs['params'] = params

        response = getattr(self.page.request, method.lower())(**request_kwargs)

        return {
            "content": response.text(),
            "status": response.status,
            "headers": dict(response.headers),
            "json": response.json() if "application/json" in response.headers.get("content-type", "") else None
        }

    def get(self, url: str, **kwargs) -> Dict[str, Any]:
        return self.request('GET', url, **kwargs)

    def post(self, url: str, **kwargs) -> Dict[str, Any]:
        return self.request('POST', url, **kwargs)

    def put(self, url: str, **kwargs) -> Dict[str, Any]:
        return self.request('PUT', url, **kwargs)

    def delete(self, url: str, **kwargs) -> Dict[str, Any]:
        return self.request('DELETE', url, **kwargs)

    def patch(self, url: str, **kwargs) -> Dict[str, Any]:
        return self.request('PATCH', url, **kwargs)


def send_request(method: Literal['GET', 'POST', 'PUT', 'DELETE', 'PATCH'],
                 url: str,
                 page: Optional[Page] = None,
                 **kwargs) -> Dict[str, Any]:
    with PlaywrightRequest(page) as pr:
        return getattr(pr, method.lower())(url, **kwargs)
