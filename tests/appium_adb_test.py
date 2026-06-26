from appium import webdriver
from appium.webdriver.common.appiumby import AppiumBy
import time

# 1. 配置 Desired Capabilities (驱动参数)
desired_caps = {
                   'platformName': 'Android',  # 平台名称
                   'deviceName': 'Samsung S24',    # 这里随便填，只是个代号
                   'udid': 'R3CW60ABCDE',          # ⚠️ 这里必须填真实的！(替换为你 adb devices 查到的序列号)
                   'appPackage': 'com.android.settings',  # 要打开的应用包名（这里是系统设置）
                   'appActivity': '.Settings',  # 应用的启动活动名
                   'automationName': 'UiAutomator2',  # 安卓自动化引擎
                   'noReset': True,  # 不重置应用状态（保留应用数据）
                   'unicodeKeyboard': True,  # 支持中文输入
                   'resetKeyboard': True  # 测试结束后重置回原键盘
               }

print("🚀 正在连接手机并启动【设置】应用...")

# 2. 初始化 Appium 驱动，连接到本地启动的 Appium 服务
driver = webdriver.Remote('http://localhost:4723', desired_caps)

# 等待应用启动加载
time.sleep(3)
print("✅ 应用已成功启动！")

try:
    # 3. 执行简单的自动化操作：点击设置里的“搜索”按钮
    # 这里使用元素的 ID 进行定位（不同手机品牌/系统版本的 ID 可能略有不同）
    print("👉 正在寻找并点击搜索按钮...")
    # 尝试通过 ID 定位搜索按钮（三星/原生安卓常见 ID）
    search_button = driver.find_element(AppiumBy.ID, "com.android.settings:id/search_action_bar")
    search_button.click()

    time.sleep(2)
    print("🎉 成功点击了搜索按钮！自动化测试完美运行！")

except Exception as e:
    print(f"❌ 发生错误: {e}")

finally:
    # 4. 结束会话，退出应用
    time.sleep(2)
    print("👋 测试结束，正在关闭连接...")
    driver.quit()