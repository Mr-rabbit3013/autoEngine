from paddleocr import PPStructure
import cv2
import pyautogui

# 初始化UI检测模型
engine = PPStructure(show_log=False, use_angle_cls=False)
# 截图
screen = pyautogui.screenshot()
screen.save("temp.png")
# 检测UI元素
result = engine("temp.png")
# 筛选输入框
input_boxes = [elem['bbox'] for elem in result if elem['type'] == 'input']
print(f"识别到{len(input_boxes)}个输入框：{input_boxes}")

# 绘制标注框
img = cv2.imread("temp.png")
for box in input_boxes:
    x1, y1 = int(box[0][0]), int(box[0][1])
    x2, y2 = int(box[2][0]), int(box[2][1])
    cv2.rectangle(img, (x1, y1), (x2, y2), (0,0,255), 2)
cv2.imshow("PaddleOCR-UI Input Box", img)
cv2.waitKey(0)