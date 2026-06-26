import ctypes
import time
import subprocess
import psutil


# ------------------- 辅助函数：检查讲述人是否运行 -------------------
def is_narrator_running():
    """检查讲述人进程（Narrator.exe）是否正在运行"""
    for proc in psutil.process_iter(['name', 'pid']):
        if proc.info['name'] == 'Narrator.exe':
            return proc.info['pid']  # 返回进程ID，方便后续关闭
    return None


# ------------------- 方式2：启动讲述人进程 + 100秒后自动关闭 -------------------
def start_narrator_by_process(auto_close_seconds=100):
    """
    直接启动 Narrator.exe 进程开启讲述人，指定时间后自动关闭
    :param auto_close_seconds: 自动关闭延迟时间（秒），默认100秒
    优势：适配快捷键失效的场景；注意：部分系统可能需要管理员权限
    """
    try:
        # 检查讲述人是否已运行
        narrator_pid = is_narrator_running()
        if narrator_pid:
            print(f"✅ 讲述人已在运行（进程ID：{narrator_pid}）")
            # 若已运行，仍等待指定时间后关闭
            print(f"将在 {auto_close_seconds} 秒后关闭讲述人...")
            time.sleep(auto_close_seconds)
            return stop_narrator_by_process()

        # 启动讲述人进程（系统路径：C:\Windows\System32\Narrator.exe）
        print("正在通过进程方式开启讲述人...")
        subprocess.Popen(
            ["C:\\Windows\\System32\\Narrator.exe"],
            creationflags=subprocess.CREATE_NO_WINDOW  # 不弹出控制台窗口
        )
        time.sleep(2)  # 等待进程启动

        # 验证启动是否成功
        narrator_pid = is_narrator_running()
        if narrator_pid:
            print(f"✅ 进程方式开启讲述人成功（进程ID：{narrator_pid}）")
            print(f"将在 {auto_close_seconds} 秒后自动关闭...")
            # 等待指定时间（100秒）
            time.sleep(auto_close_seconds)
            # 关闭讲述人进程
            return stop_narrator_by_process()
        else:
            print("❌ 进程方式开启失败")
            return False
    except PermissionError:
        print("❌ 权限不足，请以管理员身份运行脚本！")
        return False
    except Exception as e:
        print(f"❌ 进程方式出错：{e}")
        return False


# ------------------- 新增：关闭讲述人进程 -------------------
def stop_narrator_by_process():
    """强制关闭讲述人进程"""
    try:
        narrator_pid = is_narrator_running()
        if not narrator_pid:
            print("❌ 讲述人进程未运行，无需关闭")
            return True

        # 根据PID终止进程
        proc = psutil.Process(narrator_pid)
        proc.terminate()  # 优雅终止
        time.sleep(1)  # 等待进程退出

        # 验证是否关闭成功
        if is_narrator_running() is None:
            print("✅ 讲述人进程已成功关闭")
            return True
        else:
            # 优雅终止失败则强制杀死
            proc.kill()
            time.sleep(1)
            if is_narrator_running() is None:
                print("✅ 强制杀死讲述人进程成功")
                return True
            else:
                print("❌ 关闭讲述人进程失败")
                return False
    except psutil.NoSuchProcess:
        print("✅ 讲述人进程已不存在")
        return True
    except PermissionError:
        print("❌ 关闭进程权限不足，请以管理员身份运行！")
        return False
    except Exception as e:
        print(f"❌ 关闭讲述人进程出错：{e}")
        return False


# ------------------- 主调用入口 -------------------
if __name__ == "__main__":
    # 启动讲述人，100秒后自动关闭（默认参数就是100秒，也可手动指定）
    start_narrator_by_process(auto_close_seconds=100)

    # 可选：单独关闭讲述人（取消注释即可）
    # stop_narrator_by_process()