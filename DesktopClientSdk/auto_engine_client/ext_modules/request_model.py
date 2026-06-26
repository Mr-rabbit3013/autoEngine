# -*- coding:utf-8 -*-
# Time:2/25/25 AM10:12
# Author:秋田
# FileName:request_model.py
# SoftWare:PyCharm
import json

import requests


def send_get_request(url, headers=None, params=None):
    """
    发送一个带有自定义 headers 和 parameters 的 GET 请求。
    """
    try:
        if isinstance(headers, str):
            request_header = json.loads(headers)
        else:
            request_header = headers
        if isinstance(params, str):
            request_params = json.loads(params)
        else:
            request_params = params
        response = requests.get(url, headers=request_header, params=request_params)
        print(f"GET 请求 URL: {response.url}")
        print(f"响应状态码: {response.status_code}")
        return {'ok': response.ok, 'text': response.text, 'response': response}
    except requests.exceptions.RequestException as e:
        print(f"GET 请求失败: {e}")
        return None


def send_post_request(url, headers=None, data=None):
    """
    发送一个带有自定义 headers 和 data 的 POST 请求。
    """
    try:
        response = requests.post(url, headers=headers, json=data)
        print(f"POST 请求 URL: {url}")
        print(f"响应状态码: {response.status_code}")
        return {'ok': response.ok, 'text': response.text, 'response': response}
    except requests.exceptions.RequestException as e:
        print(f"POST 请求失败: {e}")
        return None


if __name__ == '__main__':
    url = "https://httpbin.org/get"
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Authorization": "Bearer your_token_here"
    }
    params = {
        "key1": "value1",
        "key2": "value2"
    }
    response = send_get_request(url, headers=headers, params=params)
    if response:
        print("响应内容:", response.json())
    url = "https://httpbin.org/post"
    headers = {
        "Content-Type": "application/json",
        "Authorization": "Bearer your_token_here"
    }
    data = {
        "username": "test_user",
        "password": "test_password"
    }

    response = send_post_request(url, headers=headers, data=data)
    if response:
        print("响应内容:", response.json())
