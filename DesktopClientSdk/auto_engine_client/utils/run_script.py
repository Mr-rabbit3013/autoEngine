# -*- coding:utf-8 -*-
# Time:2/7/25 PM2:18
# Author:秋田
# FileName:run_script.py
# SoftWare:PyCharm

import logging
import threading
from typing import Any, Dict, List

from auto_engine_client.models.native_ui_function_model import NativeUiFunctionModel


# 假设这些类和方法已经定义好了
class NormalResponse:
    def __init__(self, code: int = 0, message: str = "", data: Any = None):
        self.code = code
        self.message = message
        self.data = data


class NativeFunctionModel:
    def __init__(self, data: Dict[str, Any]):
        self.data = data

    def parseObjects(self, cachedMap: Dict[str, Any]) -> List[Any]:
        # 解析对象的具体实现
        return []

    def parseClass(self) -> List[type]:
        # 解析类的具体实现
        return []


class RunScriptModel:
    def __init__(self, data: Dict[str, Any], actionId: str, action: str):
        self.data = data
        self.actionId = actionId
        self.action = action

    def parseObjects(self, cachedMap: Dict[str, Any]) -> List[Any]:
        # 解析对象的具体实现
        return []

    def parseClass(self) -> List[type]:
        # 解析类的具体实现
        return []


class CallMethodModel:
    def __init__(self, data: Dict[str, Any]):
        self.data = data

    def base64toSelector(self) -> Any:
        # 将 base64 转换为选择器的具体实现
        return None

    def parseObjects(self, cachedMap: Dict[str, Any]) -> List[Any]:
        # 解析对象的具体实现
        return []

    def parseClass(self) -> List[type]:
        # 解析类的具体实现
        return []


class UIAutomator:
    @staticmethod
    def getInstance():
        # 获取 UIAutomator 实例的具体实现
        return UIAutomator()

    def touch(self, x: int, y: int) -> Any:
        # 触摸操作的具体实现
        return None


class BySelector:
    pass


class By:
    pass


# 其他辅助类和方法
class TextUtils:
    @staticmethod
    def isEmpty(s: str) -> bool:
        return s is None or len(s.strip()) == 0


class Build:
    VERSION_CODES = {
        'N': 24
    }

    @staticmethod
    def getVersion() -> int:
        # 获取当前版本的具体实现
        return 24  # 假设当前版本是 N (Android 7.0)


class Logger:
    @staticmethod
    def d(tag: str, message: str):
        logging.debug(f"{tag}: {message}")


ERROR_METHOD_HAS_DOING = 1
ERROR_METHOD_DONE_ERROR = 2
KEY_RUN_DYNAMES_FUNCTION = "run_dynames_function"
KEY_RUN_NATIVE_FUNCTION = "run_native_function"
KEY_RUN_CALL_FUNCTION = "run_call_function"
KEY_RUN_ON_UI_NATIVE_FUNCTION = "run_on_ui_native_function"


class Handler:
    def __init__(self):
        self.mCachedScriptMap: Dict[str, str] = {}
        self.mFuncInvokerCls: List[str] = []
        self.mHandlerCallback = None
        self.mCachedResult = None
        self.mHandlerLock = threading.Lock()
        self.TAG = "Handler"

    def isInDynamesClass(self, className: str) -> bool:
        # 检查类名是否在动态类列表中的具体实现
        return True

    def isExtFunction(self, method: str) -> bool:
        # 检查方法是否是扩展函数的具体实现
        return False

    def handlerNativeFunction(self, model: NativeFunctionModel, cachedMap: Dict[str, Any]) -> Any:
        if model is None:
            return NormalResponse()

        method = model.data.get('method')
        threadClazz = None
        invokerObj = None

        try:
            if TextUtils.isEmpty(model.data.get('className')):
                return NormalResponse()

            if not self.isInDynamesClass(model.data.get('className')):
                return "action not support"

            if model.data.get('className') == self.__class__.__name__ and method == "createNewJavaObj":
                if Build.getVersion() >= Build.VERSION_CODES['N']:
                    if not TextUtils.isEmpty(model.data.get('obj')):
                        invokerObj = cachedMap.get(model.data.get('obj'))

                    pythonInputObj = model.parseObjects(cachedMap)
                    result = self.createNewJavaObj(pythonInputObj[0], pythonInputObj[1], cachedMap)
                    return result
                return None
            else:
                threadClazz = globals()[model.data.get('className')]
                if not TextUtils.isEmpty(model.data.get('obj')):
                    invokerObj = cachedMap.get(model.data.get('obj'))

                functionMethod = getattr(threadClazz, method)
                result = None
                if Build.getVersion() >= Build.VERSION_CODES['N']:
                    result = functionMethod(*model.parseObjects(cachedMap))
                return result
        except KeyError as e:
            raise RuntimeError(e)
        except AttributeError as e:
            raise RuntimeError(e)
        except Exception as e:
            raise RuntimeError(e)

    def createNewJavaObj(self, className: str, objName: str, cachedMap: Dict[str, Any]) -> Any:
        # 创建新 Java 对象的具体实现
        return None

    def handlerScript(self, scriptModel: RunScriptModel, cachedMap: Dict[str, Any]) -> Any:
        if scriptModel is None:
            return "action un done"

        try:
            method = scriptModel.data.get('method')
            obj = UIAutomator.getInstance()
            threadClazz = None

            if self.isExtFunction(method):
                obj = self

            threadClazz = type(obj)

            if not self.isInDynamesClass(scriptModel.data.get('className')):
                return "action not support"

            if method == "touch" and scriptModel.parseClass()[0] == int:
                objects = []
                if Build.getVersion() >= Build.VERSION_CODES['N']:
                    objects = scriptModel.parseObjects(cachedMap)

                return UIAutomator.getInstance().touch(objects[0], objects[1])
            else:
                functionMethod = getattr(threadClazz, method)
                result = None
                if Build.getVersion() >= Build.VERSION_CODES['N']:
                    result = functionMethod(*scriptModel.parseObjects(cachedMap))
                return result
        except Exception as e:
            e.printStackTrace()
            return None

    def handlerSelectorMethod(self, model: CallMethodModel, cachedMap: Dict[str, Any]) -> BySelector:
        if model is None:
            return None

        try:
            method = model.data.get('method')
            obj = model.base64toSelector()
            threadClazz = None
            result = None

            if obj is not None:
                threadClazz = type(obj)
                functionMethod = getattr(threadClazz, method)
                if Build.getVersion() >= Build.VERSION_CODES['N']:
                    result = functionMethod(*model.parseObjects(cachedMap))
            else:
                threadClazz = By
                functionMethod = getattr(threadClazz, method)
                if Build.getVersion() >= Build.VERSION_CODES['N']:
                    result = functionMethod(*model.parseObjects(cachedMap))

            return result
        except Exception as e:
            e.printStackTrace()
            return None

    def handlerModel(self, model: RunScriptModel, cachedMap: Dict[str, Any]) -> Any:
        if model is None:
            return NormalResponse()

        try:
            if model.actionId.strip() in self.mCachedScriptMap:
                Logger.d(self.TAG, f"message will break : {model.actionId}")
                return NormalResponse(ERROR_METHOD_HAS_DOING, "在执行中", None)
            else:
                Logger.d(self.TAG, f"message will put in key : {model.actionId} :")

            result = self.mCachedScriptMap.setdefault(model.actionId.strip(), model.actionId.strip())
            Logger.d(self.TAG,
                     f"message will put in key : {model.actionId} : {result} map size {len(self.mCachedScriptMap)}")

            if model.action == KEY_RUN_DYNAMES_FUNCTION:
                return self.handlerScript(model, cachedMap)
            elif model.action == KEY_RUN_NATIVE_FUNCTION:
                return self.handlerNativeFunction(NativeFunctionModel(model.data), cachedMap)
            elif model.action == KEY_RUN_CALL_FUNCTION:
                return self.handlerSelectorMethod(CallMethodModel(model.data), cachedMap)
            elif model.action == KEY_RUN_ON_UI_NATIVE_FUNCTION:
                import threading
                threading.Timer(0.5, self.runOnUiThread, args=(model, cachedMap)).start()
                self.mHandlerLock.acquire()
                return self.mCachedResult
            return NormalResponse()
        except Exception as e:
            response = NormalResponse()
            response.code = ERROR_METHOD_DONE_ERROR
            response.message = str(e)
            return response

    def runOnUiThread(self, model: RunScriptModel, cachedMap: Dict[str, Any]):
        result = self.handlerNativeFunction(NativeUiFunctionModel(model.data), cachedMap)
        if self.mHandlerCallback is not None:
            self.mHandlerCallback.handlerCallbackResult(result)
        self.mHandlerLock.release()

    def setExtInvokerClsList(self, functionInvokerClsList: List[str]):
        if functionInvokerClsList is None:
            return

        for invokerCls in functionInvokerClsList:
            self.mFuncInvokerCls.append(invokerCls)


# 示例使用
if __name__ == "__main__":
    handler = Handler()
    cachedMap = {}
    model = RunScriptModel(data={'method': 'touch'}, actionId='1', action=KEY_RUN_DYNAMES_FUNCTION)
    result = handler.handlerModel(model, cachedMap)
    print(result)
