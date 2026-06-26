#!/usr/bin/env bash
#
# 启动 native 机器人入口，并提供保活能力。
# 脚本会自动检测 Python 解释器、虚拟环境、XServer。
#
# 必需参数:
#   --task_token <16位字符>    任务令牌（16位字母数字组合）
#   --api_base_url <URL>       API基础URL（必须以 http:// 或 https:// 开头）
#
# 可选参数:
#   --config_id <ID>           配置ID（如果接口未返回则使用此默认值）
#   --run_mode <MODE>         运行模式（如果接口未返回则使用此默认值，默认: LOCAL）
#   --open_site <URL>         启动后自动打开的网址（留空则不打开浏览器）
#   --log_encrypt <true|false> 是否启用日志加密（默认: true）
#
# 环境变量覆盖:
#   PYTHON_BIN=/usr/bin/python3.9
#   ROBOT_MODULE=robot_start.__main__
#   ROBOT_DISPLAY=:0
#   ROBOT_HEARTBEAT_SECONDS=5
#   ROBOT_MAX_RESTARTS=0  (0 表示无限重启)
#   ROBOT_DEBUG=1  (启用调试模式，显示参数信息)
#
# 使用示例:
#   ./run-native-robot.sh --task_token abc1234567890def --api_base_url https://api.example.com
#

# 使用 set -euo pipefail 可能导致某些错误处理问题，改为更宽松的模式
set -eu

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$SCRIPT_DIR"

PYTHON_BIN="${PYTHON_BIN:-python3}"
ROBOT_MODULE="${ROBOT_MODULE:-robot_start.__main__}"
DEFAULT_DISPLAY_CANDIDATES=(":0" ":1" ":99")
HEARTBEAT_SECONDS="${ROBOT_HEARTBEAT_SECONDS:-5}"
MAX_RESTARTS="${ROBOT_MAX_RESTARTS:-0}"
DEBUG_MODE="${ROBOT_DEBUG:-0}"

# 日志函数
log_info() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] [INFO] $*" >&2
}

log_error() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] [ERROR] $*" >&2
}

log_debug() {
    if [ "$DEBUG_MODE" = "1" ]; then
        echo "[$(date '+%Y-%m-%d %H:%M:%S')] [DEBUG] $*" >&2
    fi
}

pick_display() {
    if [ -n "${ROBOT_DISPLAY:-}" ]; then
        echo "$ROBOT_DISPLAY"
        return
    fi

    for candidate in "${DEFAULT_DISPLAY_CANDIDATES[@]}"; do
        sock="/tmp/.X11-unix/X${candidate#:}"
        if [ -S "$sock" ]; then
            echo "$candidate"
            return
        fi
    done

    echo ""
}

# 验证必要的参数
validate_args() {
    local has_task_token=0
    local has_api_base_url=0
    local task_token_value=""
    local api_base_url_value=""
    
    # 遍历所有参数，检查必要参数是否存在
    local i=0
    while [ $i -lt $# ]; do
        i=$((i + 1))
        local arg="${!i}"
        
        case "$arg" in
            --task_token=*)
                has_task_token=1
                task_token_value="${arg#--task_token=}"
                ;;
            --task_token)
                has_task_token=1
                # 检查下一个参数是否是值
                if [ $i -lt $# ]; then
                    i=$((i + 1))
                    local next_arg="${!i}"
                    if [ -n "$next_arg" ] && [ "${next_arg#--}" = "$next_arg" ]; then
                        # 下一个参数不是以--开头，说明是 task_token 的值
                        task_token_value="$next_arg"
                        log_debug "task_token 值存在，长度=${#next_arg}"
                    else
                        i=$((i - 1))  # 回退
                    fi
                fi
                ;;
            --api_base_url=*)
                has_api_base_url=1
                api_base_url_value="${arg#--api_base_url=}"
                ;;
            --api_base_url)
                has_api_base_url=1
                # 检查下一个参数是否是值
                if [ $i -lt $# ]; then
                    i=$((i + 1))
                    local next_arg="${!i}"
                    if [ -n "$next_arg" ] && [ "${next_arg#--}" = "$next_arg" ]; then
                        # 下一个参数不是以--开头，说明是 api_base_url 的值
                        api_base_url_value="$next_arg"
                        log_debug "api_base_url 值存在"
                    else
                        i=$((i - 1))  # 回退
                    fi
                fi
                ;;
        esac
    done
    
    # 验证 task_token
    if [ "$has_task_token" -eq 0 ]; then
        log_error "缺少必要参数: --task_token"
        log_error "提示: task_token 是16位字符的任务令牌"
        return 1
    fi
    
    if [ -z "$task_token_value" ]; then
        log_error "task_token 参数存在但值为空"
        return 1
    fi
    
    # 验证 task_token 长度（应该是16位）
    if [ ${#task_token_value} -ne 16 ]; then
        log_error "task_token 长度无效（应为16位字符），实际长度: ${#task_token_value}"
        return 1
    fi
    
    # 验证 task_token 只包含字母和数字
    if ! echo "$task_token_value" | grep -qE '^[a-zA-Z0-9]+$'; then
        log_error "task_token 格式无效（只能包含字母和数字）"
        return 1
    fi
    
    # 验证 api_base_url
    if [ "$has_api_base_url" -eq 0 ]; then
        log_error "缺少必要参数: --api_base_url"
        log_error "提示: api_base_url 是API基础URL，例如: https://api.example.com"
        return 1
    fi
    
    if [ -z "$api_base_url_value" ]; then
        log_error "api_base_url 参数存在但值为空"
        return 1
    fi
    
    # 验证 api_base_url 格式（必须以 http:// 或 https:// 开头）
    if ! echo "$api_base_url_value" | grep -qE '^https?://'; then
        log_error "api_base_url 格式无效（必须以 http:// 或 https:// 开头）"
        return 1
    fi
    
    log_info "✅ 参数验证通过: task_token=存在(长度=${#task_token_value}), api_base_url=存在"
    return 0
}

if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
    log_error "未找到 Python 解释器 ($PYTHON_BIN)"
    exit 1
fi

if [ -n "${VIRTUAL_ENV:-}" ]; then
    log_info "Using active virtualenv: $VIRTUAL_ENV"
elif [ -f "$PROJECT_ROOT/.venv/bin/activate" ]; then
    log_info "Activating local virtualenv (.venv)"
    # shellcheck source=/dev/null
    source "$PROJECT_ROOT/.venv/bin/activate"
    PYTHON_BIN="${PYTHON_BIN:-python}"
fi

export LC_ALL=C.UTF-8
export LANG=C.UTF-8

cd "$PROJECT_ROOT" || {
    log_error "无法切换到项目目录: $PROJECT_ROOT"
    exit 1
}

run_once() {
    local exit_code=0
    
    # 验证参数
    if ! validate_args "$@"; then
        return 1
    fi
    
    # 调试模式：显示参数数量（不显示敏感信息）
    if [ "$DEBUG_MODE" = "1" ]; then
        log_debug "收到 $# 个参数"
        log_debug "Python解释器: $PYTHON_BIN"
        log_debug "机器人模块: $ROBOT_MODULE"
        # 只显示参数名，不显示值（避免泄露敏感信息）
        for arg in "$@"; do
            if [[ "$arg" == --* ]]; then
                param_name="${arg%%=*}"
                log_debug "参数: $param_name"
            fi
        done
    fi
    
    if [ "${ROBOT_NO_DISPLAY:-0}" != "1" ]; then
        detected_display="$(pick_display)"
        if [ -n "$detected_display" ]; then
            export DISPLAY="$detected_display"
            log_info "检测到现有 X Server: DISPLAY=$DISPLAY"
        else
            log_info "未检测到 X Server，继续运行（可能需要无头模式）"
        fi
    fi

    log_info "启动 native 机器人模块: $ROBOT_MODULE"
    
    # 使用 exec 执行 Python 模块，确保参数正确传递
    # 使用数组方式传递参数，避免shell解释特殊字符
    local python_args=()
    python_args+=(-m)
    python_args+=("$ROBOT_MODULE")
    
    # 将所有参数添加到数组中，确保正确传递
    for arg in "$@"; do
        python_args+=("$arg")
    done
    
    # 执行 Python 模块
    if [ "$DEBUG_MODE" = "1" ]; then
        log_debug "执行命令: $PYTHON_BIN -m $ROBOT_MODULE [参数已传递]"
    fi
    
    # 使用 set +e 临时禁用错误退出，以便捕获退出码
    set +e
    "$PYTHON_BIN" "${python_args[@]}"
    exit_code=$?
    set -e
    
    if [ $exit_code -ne 0 ]; then
        log_error "机器人进程退出，退出码: $exit_code"
    else
        log_info "机器人进程正常退出"
    fi
    
    return $exit_code
}

# 捕获信号，优雅退出
cleanup() {
    log_info "收到退出信号，正在清理..."
    exit 0
}

trap cleanup SIGTERM SIGINT

restart_count=0
while true; do
    if ! run_once "$@"; then
        exit_code=$?
        log_error "机器人启动失败，退出码: $exit_code"
        
        # 如果是参数验证失败，不重试
        if [ $exit_code -eq 1 ]; then
            log_error "参数验证失败，退出"
            exit 1
        fi
    fi
    
    restart_count=$((restart_count + 1))

    if [ "$MAX_RESTARTS" -gt 0 ] && [ "$restart_count" -gt "$MAX_RESTARTS" ]; then
        log_info "达到最大重启次数 ($MAX_RESTARTS)，退出。"
        break
    fi

    log_info "机器人进程退出，将在 ${HEARTBEAT_SECONDS}s 后重启 (第 ${restart_count} 次)。"
    sleep "$HEARTBEAT_SECONDS"
done
