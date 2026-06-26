"""
属性评估器 - 用于动态调用属性获取方法
此文件不会被 PyArmor 加密，避免 eval 变量名混淆问题
"""


class PropertyEvaluator:
    """
    属性评估器 - 提供动态属性获取功能
    
    此类不会被加密，避免 eval 在加密后的变量名混淆问题。
    """
    
    @staticmethod
    def evaluate_property(method_name, obj, timeout, context=None):
        """
        动态调用属性获取方法
        
        Args:
            method_name: 方法名字符串，如 'self._get_bounds'
            obj: 目标对象
            timeout: 超时时间
            context: 上下文对象（通常是 self）
            
        Returns:
            属性值或 None
        """
        try:
            if context is None:
                # 如果没有上下文，直接返回 None
                return None
            
            # 从方法名中提取实际的方法（如 'self._get_bounds' -> '_get_bounds'）
            if '.' in method_name:
                method_name = method_name.split('.')[-1]
            
            # 获取方法对象
            if hasattr(context, method_name):
                method = getattr(context, method_name)
                # 调用方法
                return method(obj, timeout)
            else:
                return None
                
        except Exception as e:
            print(f"PropertyEvaluator 错误: {e}")
            return None
    
    @staticmethod
    def call_mapped_method(property_map, property_name, obj, timeout, context):
        """
        根据属性映射调用对应的方法
        
        Args:
            property_map: 属性映射字典 {'visibleBounds': 'self._get_bounds'}
            property_name: 要获取的属性名
            obj: 目标对象
            timeout: 超时时间
            context: 上下文对象（self）
            
        Returns:
            属性值或 None
        """
        if property_name not in property_map:
            return None
        
        method_name = property_map[property_name]
        return PropertyEvaluator.evaluate_property(method_name, obj, timeout, context)

