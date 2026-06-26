# -*- coding:utf-8 -*-
"""
远程 OCR 接口 vs 引擎本地 OCR 对比测试

测试目标:
  验证拆分出去的远程 OCR 服务(http://192.168.102.144:9001/ocr/rapicocr)
  与引擎本地 RapidOCR(process_long_image_with_rapidocr)识别结果是否一致，
  并对比两者耗时（验证 GPU 加速效果）。

接口定义:
  POST http://192.168.102.144:9001/ocr/rapicocr
  请求: {"uuid": str, "img": "<图片URL>"}
  响应: {"uuid": str, "result": list[dict]}

用法:
  python tests/test_remote_ocr_vs_local.py [图片路径]

  所有参数可省略，省略时使用默认图片。
  本地图片会通过文件服务器转为 URL 供远程接口使用（与识别接口同一套机制）。

示例:
  python tests/test_remote_ocr_vs_local.py
  python tests/test_remote_ocr_vs_local.py rpa_service_app/game_hall/screenshots/test_pc_screenshot_604.jpg
  python tests/test_remote_ocr_vs_local.py DesktopClientSdk/tests/guandan_screenshot_1.jpg

流程:
  1. 本地图片 → 文件服务器 URL（供远程接口访问）
  2. 调用远程 OCR 接口（计时）
  3. 调用引擎本地 OCR（计时）
  4. 归一化两边结果，对比文本集合 + 坐标，输出对比报告
"""
import json
import os
import sys
import time
import uuid as uuid_module

# 将项目根目录与 DesktopClientSdk 加入 sys.path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)
sys.path.insert(0, os.path.join(PROJECT_ROOT, "DesktopClientSdk"))

import requests

# 文件服务器 URL 转换（与识别接口共用同一套机制）
from rpa_service_app.game_hall.game_entry_module import (
    _local_path_to_url,
    _load_file_server_url,
)

# ============================================================
# 配置
# ============================================================
# REMOTE_OCR_URL = "http://192.168.102.144:9001/ocr/rapicocr"
REMOTE_OCR_URL = "http://192.168.102.144:9001/ocr/rapidocr"
# 162501_detect_perception  162546_detect_perception  162618_detect_perception
DEFAULT_IMAGE_URL = "http://192.168.58.27:8000/QOIJNZSCEAUC75Z5/20260624/162618_detect_perception.png"
DEFAULT_IMAGE_PATH = r"C:\zyc_work\gitlab_code\AutoTestRPAServer\rpa_service_app\game_hall\screenshots\QOIJNZSCEAUC75Z5\20260624\162618_detect_perception.png"


def upload_image_to_file_server(image_path: str) -> str:
    """将本地图片路径转换为文件服务器 URL

    优先：若图片在 screenshots 目录下，通过路径映射转为 URL（文件服务器已 serve 该目录）。
    备选：PUT 上传到文件服务器。
    失败：返回空字符串（远程接口将无法测试，但本地 OCR 仍可跑）。
    """
    # 1. 路径映射
    url = _local_path_to_url(image_path)
    if url:
        print("[上传] 路径映射成功: {} -> {}".format(os.path.basename(image_path), url))
        return url

    # 2. PUT 上传
    file_server_url = _load_file_server_url()
    if not file_server_url:
        print("[上传][WARN] screenshot_file_server_url 未配置，无法获取图片 URL")
        return ""

    try:
        filename = os.path.basename(image_path)
        upload_url = "{}/{}".format(file_server_url.rstrip("/"), filename)
        with open(image_path, "rb") as f:
            resp = requests.put(upload_url, data=f.read(), timeout=10)
        if resp.status_code in (200, 201):
            print("[上传] 上传成功: {}".format(upload_url))
            return upload_url
        print("[上传][WARN] 上传失败 (HTTP {}): {}".format(resp.status_code, resp.text[:200]))
        return ""
    except Exception as e:
        print("[上传][WARN] 上传异常: {}".format(e))
        return ""


# ============================================================
# 远程 OCR 接口调用
# ============================================================
def call_remote_ocr(img_url: str, timeout: float = 30.0):
    """调用远程 OCR 接口，返回 (result_list, elapsed_seconds)

    返回:
      result_list: 远程接口返回的 result 字段（list[dict]），失败返回 None
      elapsed: 耗时秒数
    """
    req_uuid = str(uuid_module.uuid4())
    payload = {"uuid": req_uuid, "img": img_url}
    print("\n[远程] 请求 URL: {}".format(REMOTE_OCR_URL))
    print("[远程] uuid={}, img={}".format(req_uuid, img_url))

    start = time.time()
    resp = requests.post(
        REMOTE_OCR_URL,
        json=payload,
        headers={"Content-Type": "application/json"},
        timeout=timeout,
    )
    elapsed = time.time() - start

    print("[远程] 状态码: {}, 耗时: {:.3f}s".format(resp.status_code, elapsed))

    if resp.status_code != 200:
        print("[远程][FAIL] 响应: {}".format(resp.text[:500]))
        return None, elapsed

    data = resp.json()
    result = data.get("result")
    if not isinstance(result, list):
        print("[远程][FAIL] result 不是 list: {}".format(json.dumps(data, ensure_ascii=False)[:500]))
        return None, elapsed

    print("[远程] 识别到 {} 条文本".format(len(result)))
    return result, elapsed




    # try:
    #     start = time.time()
    #     resp = requests.post(
    #         REMOTE_OCR_URL,
    #         json=payload,
    #         headers={"Content-Type": "application/json"},
    #         timeout=timeout,
    #     )
    #     elapsed = time.time() - start
    #
    #     print("[远程] 状态码: {}, 耗时: {:.3f}s".format(resp.status_code, elapsed))
    #
    #     if resp.status_code != 200:
    #         print("[远程][FAIL] 响应: {}".format(resp.text[:500]))
    #         return None, elapsed
    #
    #     data = resp.json()
    #     result = data.get("result")
    #     if not isinstance(result, list):
    #         print("[远程][FAIL] result 不是 list: {}".format(json.dumps(data, ensure_ascii=False)[:500]))
    #         return None, elapsed
    #
    #     print("[远程] 识别到 {} 条文本".format(len(result)))
    #     return result, elapsed
    #
    # except requests.exceptions.Timeout:
    #     print("[远程][FAIL] 请求超时")
    # except requests.exceptions.ConnectionError:
    #     print("[远程][FAIL] 连接失败，请检查服务器地址")
    # except Exception as e:
    #     print("[远程][FAIL] 异常: {}".format(e))
    # return None, 0.0


# ============================================================
# 引擎本地 OCR 调用
# ============================================================
def call_local_ocr(image_path: str):
    """调用引擎本地 OCR，返回 (result_list, elapsed_seconds)

    本地 OCR 返回格式: [{"text": str, "rect": (x, y, w, h)}, ...]
    """
    print("\n[本地] 引擎 RapidOCR: {}".format(image_path))
    try:
        # 懒加载：避免当前环境缺少 cv2/rapidocr 时影响远程接口测试
        from auto_engine_client.drivers.ocr_driver_impl import process_long_image_with_rapidocr
    except Exception as e:
        print("[本地][SKIP] 引擎本地 OCR 依赖不可用: {}".format(e))
        print("[本地][SKIP] 如需对比本地OCR，请在安装 cv2/rapidocr_onnxruntime 的环境运行")
        return None, 0.0

    try:
        start = time.time()
        result = process_long_image_with_rapidocr(image_path)
        elapsed = time.time() - start

        if not isinstance(result, list):
            print("[本地][FAIL] 返回不是 list: {}".format(result))
            return None, elapsed

        print("[本地] 识别到 {} 条文本, 耗时: {:.3f}s".format(len(result), elapsed))
        return result, elapsed
    except Exception as e:
        print("[本地][FAIL] 异常: {}".format(e))
        return None, 0.0


# ============================================================
# 结果归一化与对比
# ============================================================
def _parse_rect(rect):
    """把各种 rect 格式归一化为 (left, top, right, bottom)

    兼容:
      - (x, y, w, h)        → 本地 RapidOCR 格式
      - (left, top, right, bottom)
      - [[x1,y1],[x2,y2],[x3,y3],[x4,y4]]  → 四点多边形
      - {"left","top","right","bottom"}
    返回归一化后的 (left, top, right, bottom) 或 None
    """
    try:
        # dict 形式
        if isinstance(rect, dict):
            if all(k in rect for k in ("left", "top", "right", "bottom")):
                return (rect["left"], rect["top"], rect["right"], rect["bottom"])
            return None

        # 四点多边形 [[x,y]*4]
        if isinstance(rect, (list, tuple)) and len(rect) >= 4 and isinstance(rect[0], (list, tuple)):
            xs = [p[0] for p in rect if len(p) >= 2]
            ys = [p[1] for p in rect if len(p) >= 2]
            if xs and ys:
                return (min(xs), min(ys), max(xs), max(ys))
            return None

        # 四元组
        if isinstance(rect, (list, tuple)) and len(rect) == 4:
            a, b, c, d = rect
            # 启发式判断: 若第3、4个值明显大于前两个且像宽高（w,h 通常较小），
            # 则视为 (x,y,w,h)；否则视为 (l,t,r,b)。
            # 简单规则: 若 c<a 或 d<b 不可能为宽高，判定为 (l,t,r,b)
            if c < a or d < b:
                return (a, b, c, d)
            # 默认本地格式 (x,y,w,h) → 转 (l,t,r,b)
            return (a, b, a + c, b + d)
    except Exception:
        return None
    return None


def normalize_results(raw_list, source: str):
    """把原始结果列表归一化为 [{text, rect:(l,t,r,b)}]

    Args:
      raw_list: 远程或本地返回的原始 list[dict]
      source: "remote" / "local"，用于字段名容错
    """
    norm = []
    if not raw_list:
        return norm

    for item in raw_list:
        if not isinstance(item, dict):
            continue
        text = item.get("text") or item.get("txt") or ""
        if not isinstance(text, str):
            text = str(text) if text is not None else ""
        text = text.strip()

        rect_raw = item.get("rect") or item.get("box") or item.get("bbox")
        rect = _parse_rect(rect_raw)
        norm.append({"text": text, "rect": rect})
    return norm


def compare_results(remote_norm, local_norm, remote_elapsed, local_elapsed):
    """全量逐条对比两边结果，打印报告

    核心输出：并排对比表（每行一对：远程 | 本地 | 偏移 | 状态），一眼区分差异。

    配对策略（两轮，保留所有信息含重复文本）：
      第1轮：文本完全相同 + 中心点距离最近 → 状态 ✓(一致) / ≈(文本同坐标偏)
      第2轮：剩余项按位置最近配对（不管文本）→ 状态 ≠(文本不同但位置近)
      配不上的 → [仅远程] / [仅本地]
    """
    print("\n" + "=" * 70)
    print("对比报告")
    print("=" * 70)

    # 1. 耗时 + 数量
    print("\n[耗时] 远程 {:.3f}s | 本地 {:.3f}s".format(remote_elapsed, local_elapsed))
    if remote_elapsed > 0 and local_elapsed > 0:
        ratio = local_elapsed / remote_elapsed if remote_elapsed else 0
        print("       本地/远程 = {:.2f}x （远程{}于本地）".format(
            ratio, "快" if remote_elapsed < local_elapsed else "慢"))
    print("[数量] 远程 {} 条 | 本地 {} 条 | 差值 {} 条".format(
        len(remote_norm), len(local_norm), abs(len(remote_norm) - len(local_norm))))

    def _sort_key(item):
        r = item.get("rect")
        if r and len(r) >= 4:
            return (r[1], r[0])
        return (0, 0)

    DISTANCE_THRESHOLD = 50  # 配对距离阈值（像素），放宽便于看出文本差异
    COORD_MATCH_THRESHOLD = 5  # 坐标一致阈值

    remote_indexed = [dict(item, _idx=i) for i, item in enumerate(remote_norm)]
    local_indexed = [dict(item, _idx=i) for i, item in enumerate(local_norm)]

    pairs = []  # [(remote_item_or_None, local_item_or_None, distance, status)]
    used_local_idx = set()
    used_remote_idx = set()

    # 第1轮：文本完全相同 + 位置最近
    for r in remote_indexed:
        if not r.get("rect"):
            continue
        best = None
        best_dist = float("inf")
        for l in local_indexed:
            if l["_idx"] in used_local_idx or not l.get("rect"):
                continue
            if r["text"] != l["text"]:
                continue
            d = _center_distance(r["rect"], l["rect"])
            if d < best_dist:
                best_dist = d
                best = l
        if best is not None and best_dist <= DISTANCE_THRESHOLD:
            status = "✓" if best_dist <= COORD_MATCH_THRESHOLD else "≈"
            pairs.append((r, best, best_dist, status))
            used_local_idx.add(best["_idx"])
            used_remote_idx.add(r["_idx"])

    # 第2轮：剩余项按位置最近配对（不管文本，暴露文本差异）
    remain_remote = [r for r in remote_indexed if r["_idx"] not in used_remote_idx and r.get("rect")]
    remain_local = [l for l in local_indexed if l["_idx"] not in used_local_idx and l.get("rect")]
    for r in remain_remote:
        best = None
        best_dist = float("inf")
        for l in remain_local:
            if l["_idx"] in used_local_idx:
                continue
            d = _center_distance(r["rect"], l["rect"])
            if d < best_dist:
                best_dist = d
                best = l
        if best is not None and best_dist <= DISTANCE_THRESHOLD:
            pairs.append((r, best, best_dist, "≠"))
            used_local_idx.add(best["_idx"])
            used_remote_idx.add(r["_idx"])

    # 未配对项
    only_remote = [r for r in remote_indexed if r["_idx"] not in used_remote_idx]
    only_local = [l for l in local_indexed if l["_idx"] not in used_local_idx]

    # 把"仅远程""仅本地"也加入 pairs 表，统一展示
    for r in only_remote:
        pairs.append((r, None, None, "仅远程"))
    for l in only_local:
        pairs.append((None, l, None, "仅本地"))

    # 按位置排序（取远程或本地的 top）
    def _pair_sort_key(p):
        r_item, l_item = p[0], p[1]
        rect = (r_item or l_item).get("rect")
        if rect and len(rect) >= 4:
            return (rect[1], rect[0])
        return (0, 0)
    pairs.sort(key=_pair_sort_key)

    # ============ 核心：并排对比表 ============
    print("\n" + "=" * 100)
    print("并排对比表（每行一对，按位置从上到下）")
    print("  状态: ✓=完全一致  ≈=文本同但坐标偏  ≠=文本不同但位置近  仅远程/仅本地=单方识别")
    print("=" * 100)
    # 表头
    print("{:<4} {:<26} {:<22} {:<26} {:<22} {:>7}".format(
        "#", "远程文本", "远程rect", "本地文本", "本地rect", "偏移/状态"))
    print("-" * 100)

    stat = {"✓": 0, "≈": 0, "≠": 0, "仅远程": 0, "仅本地": 0}
    for i, (r, l, d, status) in enumerate(pairs, 1):
        stat[status] = stat.get(status, 0) + 1
        r_text = _trunc(r["text"], 24) if r else ""
        r_rect = _fmt_rect(r["rect"]) if r else ""
        l_text = _trunc(l["text"], 24) if l else ""
        l_rect = _fmt_rect(l["rect"]) if l else ""
        offset = "{:.0f}px".format(d) if d is not None else "-"
        print("{:<4} {:<26} {:<22} {:<26} {:<22} {:>7} {}".format(
            i, r_text, r_rect, l_text, l_rect, offset, status))
    print("-" * 100)
    print("统计: ✓一致={}  ≈坐标偏={}  ≠文本异={}  仅远程={}  仅本地={}".format(
        stat.get("✓", 0), stat.get("≈", 0), stat.get("≠", 0),
        stat.get("仅远程", 0), stat.get("仅本地", 0)))

    # ============ 详细：仅一方有的差异项（带完整文本，不截断）============
    if only_remote:
        print("\n[仅远程识别到]（本地漏识别，共 {} 条，完整文本）".format(len(only_remote)))
        for r in sorted(only_remote, key=_sort_key):
            print("  '{}' @ {}".format(r["text"], _fmt_rect(r.get("rect"))))
    if only_local:
        print("\n[仅本地识别到]（远程漏识别，共 {} 条，完整文本）".format(len(only_local)))
        for l in sorted(only_local, key=_sort_key):
            print("  '{}' @ {}".format(l["text"], _fmt_rect(l.get("rect"))))

    # ============ 文本不同的配对（完整文本便于核查）============
    diff_pairs = [(r, l, d) for r, l, d, s in [(p[0], p[1], p[2], p[3]) for p in pairs] if s == "≠"]
    if diff_pairs:
        print("\n[文本不同的配对]（位置近但文本有差异，共 {} 对）".format(len(diff_pairs)))
        for r, l, d in diff_pairs:
            print("  偏移 {:.0f}px".format(d))
            print("    远程: '{}' @ {}".format(r["text"], _fmt_rect(r["rect"])))
            print("    本地: '{}' @ {}".format(l["text"], _fmt_rect(l["rect"])))

    # ============ 结论 ============
    print("\n" + "-" * 100)
    print("[结论]")
    match_count = stat.get("✓", 0) + stat.get("≈", 0)
    total = len(pairs)
    print("  完全一致(✓): {}/{} = {:.1f}%".format(
        stat.get("✓", 0), total, 100.0 * stat.get("✓", 0) / total if total else 0))
    print("  文本一致(✓+≈): {}/{} = {:.1f}%".format(
        match_count, total, 100.0 * match_count / total if total else 0))
    if not only_remote and not only_local and stat.get("≠", 0) == 0:
        print("  ✓ 两边识别结果完全一致")
    else:
        print("  ✗ 两边存在差异（见上方）")
    print("-" * 100)

    return not (only_remote or only_local or stat.get("≠", 0))


def _trunc(s: str, n: int) -> str:
    """截断字符串到指定显示宽度（中文按2宽度近似处理）"""
    if not s:
        return ""
    # 简单按字符数截断（终端中文宽度问题暂不精确处理）
    if len(s) > n:
        return s[:n - 1] + "…"
    return s


def _fmt_rect(rect):
    """格式化 rect 显示"""
    if not rect or len(rect) < 4:
        return "(无坐标)"
    return "({},{},{},{})".format(*(int(v) for v in rect[:4]))


def _center_distance(rect_a, rect_b):
    """计算两个 rect 中心点的欧氏距离"""
    if not rect_a or not rect_b or len(rect_a) < 4 or len(rect_b) < 4:
        return float("inf")
    ax = (rect_a[0] + rect_a[2]) / 2.0
    ay = (rect_a[1] + rect_a[3]) / 2.0
    bx = (rect_b[0] + rect_b[2]) / 2.0
    by = (rect_b[1] + rect_b[3]) / 2.0
    return ((ax - bx) ** 2 + (ay - by) ** 2) ** 0.5


# ============================================================
# 主流程
# ============================================================
def main(image_url: str, image_path: str):
    print("#" * 70)
    print("# 远程 OCR 接口 vs 引擎本地 OCR 对比测试")
    print("#" * 70)
    print("图片 URL（远程接口用）: {}".format(image_url))
    print("图片路径（本地OCR用）: {}".format(image_path))

    # 1. 检查本地图片
    if not os.path.isfile(image_path):
        print("[FAIL] 本地图片文件不存在: {}".format(image_path))
        return
    print("本地图片大小: {:.2f} KB".format(os.path.getsize(image_path) / 1024.0))

    # 2. 确定远程接口用的图片 URL
    #    优先用传入的 image_url；若为空则尝试上传本地图片到文件服务器
    img_url = image_url
    if not img_url:
        img_url = upload_image_to_file_server(image_path)

    # 3. 调用远程 OCR
    remote_raw = None
    remote_elapsed = 0.0
    if img_url:
        remote_raw, remote_elapsed = call_remote_ocr(img_url)
    else:
        print("\n[远程][SKIP] 未获取到图片 URL，跳过远程 OCR（本地 OCR 仍会执行）")

    # 4. 调用本地 OCR（用本地绝对路径）
    local_raw, local_elapsed = call_local_ocr(image_path)

    # 5. 归一化 + 对比
    if remote_raw is None and local_raw is None:
        print("\n[FAIL] 两边 OCR 均失败，无可对比结果")
        return

    remote_norm = normalize_results(remote_raw, "remote") if remote_raw is not None else []
    local_norm = normalize_results(local_raw, "local") if local_raw is not None else []

    # 6. 打印原始结果（仅前 5 条，用于核查字段格式差异；完整清单见对比报告）
    print("\n[远程原始结果]（前 5 条，用于核对字段格式）")
    if remote_raw:
        for item in remote_raw[:5]:
            print("  {}".format(json.dumps(item, ensure_ascii=False)))
    else:
        print("  （无）")

    print("\n[本地原始结果]（前 5 条，用于核对字段格式）")
    if local_raw:
        for item in local_raw[:5]:
            print("  {}".format(json.dumps(item, ensure_ascii=False, default=str)))
    else:
        print("  （无）")

    # 7. 对比报告（全量逐条对比，含完整识别清单）
    if remote_raw is not None and local_raw is not None:
        compare_results(remote_norm, local_norm, remote_elapsed, local_elapsed)
    else:
        print("\n[INFO] 一方缺失，跳过对比（仅展示各自结果）")


if __name__ == "__main__":
    # 命令行参数（均可选，省略时用顶部 DEFAULT_* 常量）:
    #   python tests/test_remote_ocr_vs_local.py [图片URL] [本地图片路径]
    #   只传一个参数时视为本地图片路径（URL 用默认值）
    args = sys.argv[1:]
    image_url = DEFAULT_IMAGE_URL
    image_path = DEFAULT_IMAGE_PATH

    if len(args) == 1:
        # 单参数：若是 http URL 则作为图片URL，否则作为本地路径
        if args[0].startswith("http://") or args[0].startswith("https://"):
            image_url = args[0]
        else:
            image_path = args[0]
            if not os.path.isabs(image_path):
                image_path = os.path.join(PROJECT_ROOT, image_path)
    elif len(args) >= 2:
        image_url = args[0]
        image_path = args[1]
        if not os.path.isabs(image_path):
            image_path = os.path.join(PROJECT_ROOT, image_path)

    main(image_url, image_path)
