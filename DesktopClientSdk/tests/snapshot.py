from playwright.sync_api import sync_playwright
import urllib.parse

def download_baidu_logo_original():
    with sync_playwright() as p:
        # 1. 启动浏览器，打开百度首页
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        page.goto("https://www.baidu.com")  # 访问百度首页

        # 2. 定位目标img元素（通过id="s_lg_img_new"精准定位）
        logo_img_element = page.locator("#s_lg_img_new")
        # 等待元素加载完成，确保能获取到src属性
        # logo_img_element.wait_for()

        # 3. 获取img元素的src属性值（图片的原始地址）
        img_src = logo_img_element.get_attribute("src")
        print(f"获取到百度logo图片地址：{img_src}")

        # 4. 补全图片URL（原始src是//开头，需要拼接https:转为完整可访问地址）
        if img_src.startswith("//"):
            img_full_url = f"https:{img_src}"
        else:
            img_full_url = img_src

        # 5. 下载图片并保存到本地
        # 使用playwright的request.get请求图片资源，无需额外引入requests库
        response = page.request.get(img_full_url)
        # 验证请求是否成功
        if response.ok:
            # 指定本地保存路径（当前脚本目录下，文件名为baidu_logo_original.png）
            save_path = "./baidu_logo_original.png"
            # 将响应内容（图片二进制数据）写入本地文件
            with open(save_path, "wb") as f:
                f.write(response.body())
            print(f"百度logo原图已成功保存到：{save_path}")
        else:
            print(f"下载图片失败，响应状态码：{response.status}")

        # 6. 关闭浏览器
        browser.close()

if __name__ == "__main__":
    download_baidu_logo_original()