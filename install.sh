#!/usr/bin/env bash
# 安装脚本：安装项目所需的环境和依赖
# Usage: bash install.sh

set -e  # 遇到错误立即退出

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_PATH="${PROJECT_ROOT}/.venv"

echo "=========================================="
echo ">> 开始安装 Search-Engine 项目环境"
echo "=========================================="

# ==========================================
# 1. 检查系统依赖
# ==========================================
echo ""
echo ">> 1. 检查系统依赖..."

# 检查 Python3
if ! command -v python3 >/dev/null 2>&1; then
    echo "❌ 错误: 未找到 python3，请先安装 Python 3"
    exit 1
fi
echo "✅ Python3: $(python3 --version)"

# 检查并安装 python3-venv 包
PYTHON_VERSION=$(python3 --version | awk '{print $2}')
PYTHON_MAJOR_MINOR=$(echo $PYTHON_VERSION | cut -d. -f1,2)

# 实际测试创建虚拟环境来检查 venv 是否完整
TEST_VENV="/tmp/test_venv_$$"
if ! python3 -m venv "$TEST_VENV" 2>/dev/null || [[ ! -f "$TEST_VENV/bin/python3" ]]; then
    echo "⚠️  python3-venv 未安装或不完整，尝试安装..."
    echo ">> 需要 sudo 权限安装 python${PYTHON_MAJOR_MINOR}-venv"
    sudo apt update && sudo apt install -y python${PYTHON_MAJOR_MINOR}-venv || {
        echo "❌ 无法安装 python3-venv"
        echo "💡 请手动执行: sudo apt install python${PYTHON_MAJOR_MINOR}-venv"
        rm -rf "$TEST_VENV" 2>/dev/null || true
        exit 1
    }
    echo "✅ python3-venv 安装成功"
    # 重新测试
    rm -rf "$TEST_VENV" 2>/dev/null || true
    if ! python3 -m venv "$TEST_VENV" 2>/dev/null; then
        echo "❌ python3-venv 安装后仍无法创建虚拟环境"
        rm -rf "$TEST_VENV" 2>/dev/null || true
        exit 1
    fi
fi
rm -rf "$TEST_VENV" 2>/dev/null || true
echo "✅ python3-venv 检查通过"

# 检查 Java (Hadoop/HBase 需要)
if ! command -v java >/dev/null 2>&1; then
    echo "⚠️  警告: 未找到 Java，Hadoop/HBase 可能无法运行"
else
    echo "✅ Java: $(java -version 2>&1 | head -1)"
fi

# 检查 wget/curl (下载需要)
if ! command -v wget >/dev/null 2>&1 && ! command -v curl >/dev/null 2>&1; then
    echo "⚠️  警告: 未找到 wget 或 curl，某些下载功能可能不可用"
else
    echo "✅ 下载工具: 已安装"
fi

# ==========================================
# 2. 创建 Python 虚拟环境
# ==========================================
echo ""
echo ">> 2. 配置 Python 虚拟环境..."

# 检查虚拟环境是否完整
VENV_VALID=false
if [[ -d "${VENV_PATH}" ]] && [[ -f "${VENV_PATH}/bin/activate" ]] && [[ -f "${VENV_PATH}/bin/python3" ]]; then
    VENV_VALID=true
fi

if [[ "$VENV_VALID" == true ]]; then
    echo "⚠️  虚拟环境已存在: ${VENV_PATH}"
    read -p "是否删除并重新创建? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo ">> 删除旧虚拟环境..."
        rm -rf "${VENV_PATH}"
        VENV_VALID=false
    else
        echo ">> 使用现有虚拟环境"
    fi
fi

if [[ "$VENV_VALID" == false ]]; then
    echo ">> 创建虚拟环境: ${VENV_PATH}"
    if python3 -m venv "${VENV_PATH}"; then
        # 验证虚拟环境是否创建成功
        if [[ -f "${VENV_PATH}/bin/activate" ]] && [[ -f "${VENV_PATH}/bin/python3" ]]; then
            echo "✅ 虚拟环境创建成功"
        else
            echo "❌ 虚拟环境创建失败，文件不完整"
            echo "💡 请确保已安装 python3-venv: sudo apt install python${PYTHON_MAJOR_MINOR}-venv"
            exit 1
        fi
    else
        echo "❌ 虚拟环境创建失败"
        echo "💡 请确保已安装 python3-venv: sudo apt install python${PYTHON_MAJOR_MINOR}-venv"
        exit 1
    fi
fi

# ==========================================
# 3. 安装 Python 依赖
# ==========================================
echo ""
echo ">> 3. 安装 Python 依赖..."

# 激活虚拟环境（验证文件存在）
if [[ ! -f "${VENV_PATH}/bin/activate" ]]; then
    echo "❌ 错误: 虚拟环境不完整，activate 脚本不存在"
    echo "💡 请删除 .venv 目录后重新运行: rm -rf .venv && bash install.sh"
    exit 1
fi

source "${VENV_PATH}/bin/activate"

# 升级 pip
echo ">> 升级 pip..."
python -m pip install --upgrade pip >/dev/null 2>&1 || true

# 安装依赖
if [[ -f "${PROJECT_ROOT}/requirements.txt" ]]; then
    echo ">> 从 requirements.txt 安装依赖..."
    
    # 检查是否安装了 uv，如果有 uv 就用 uv (更快)
    if command -v uv >/dev/null 2>&1; then
        echo ">> 检测到 uv，使用 uv 安装依赖（更快）..."
        uv pip install -r "${PROJECT_ROOT}/requirements.txt"
    else
        echo ">> 使用 pip 安装依赖..."
        python -m pip install -r "${PROJECT_ROOT}/requirements.txt"
    fi
    echo "✅ Python 依赖安装完成"
else
    echo "⚠️  警告: 未找到 requirements.txt"
fi

# ==========================================
# 4. 安装 Chrome (爬虫需要)
# ==========================================
echo ""
echo ">> 4. 检查 Chrome 浏览器..."

if command -v google-chrome >/dev/null 2>&1 || command -v google-chrome-stable >/dev/null 2>&1; then
    echo "✅ Chrome 已安装: $(google-chrome --version 2>/dev/null || google-chrome-stable --version 2>/dev/null)"
elif command -v chromium-browser >/dev/null 2>&1; then
    echo "✅ Chromium 已安装: $(chromium-browser --version)"
else
    echo "⚠️  Chrome 未安装，爬虫脚本可能需要 Chrome"
    read -p "是否现在安装 Chrome? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo ">> 下载 Chrome..."
        cd ~
        if [[ -f "google-chrome-stable_current_amd64.deb" ]]; then
            echo ">> 使用已存在的安装包"
        else
            wget https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb || {
                echo "❌ Chrome 下载失败"
                exit 1
            }
        fi
        
        echo ">> 安装 Chrome (需要 sudo 权限)..."
        sudo apt install -y ./google-chrome-stable_current_amd64.deb || {
            echo "❌ Chrome 安装失败，请手动执行: sudo apt install ./google-chrome-stable_current_amd64.deb"
        }
        
        if command -v google-chrome >/dev/null 2>&1; then
            echo "✅ Chrome 安装成功"
        fi
    else
        echo ">> 跳过 Chrome 安装"
    fi
fi

# ==========================================
# 5. 完成
# ==========================================
echo ""
echo "=========================================="
echo "✅ 安装完成！"
echo ""
echo "下一步："
echo "  1. 运行 'source setup.sh' 激活环境并启动服务"
echo "  2. 或运行 'bash crawl.sh' 执行爬虫脚本"
echo "=========================================="

