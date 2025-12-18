#!/usr/bin/env bash
# Quick environment bootstrap for the Search-Engine project.
# Usage: source setup.sh 


# set -euo pipefail 

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_PATH="${PROJECT_ROOT}/.venv"

echo ">> 正在初始化项目环境: ${PROJECT_ROOT}"

# ==========================================
# 1. Python 环境配置
# ==========================================

# 1) Create venv if missing
if [[ ! -d "${VENV_PATH}" ]]; then
  echo ">> 未检测到虚拟环境，正在创建..."
  python3 -m venv "${VENV_PATH}"
fi

# 2) Activate venv
# 这一步通过 source 运行脚本时，会直接作用于当前终端
source "${VENV_PATH}/bin/activate"
echo ">> 🐍 Python 虚拟环境已激活 (.venv)"

# 3) Upgrade pip and install deps
if [[ -f "${PROJECT_ROOT}/requirements.txt" ]]; then
  # 检查是否安装了 uv，如果有 uv 就用 uv (更快)，没有就用 pip
  if command -v uv >/dev/null 2>&1; then
      echo ">> 检测到 uv，正在极速安装依赖..."
      uv pip install -r "${PROJECT_ROOT}/requirements.txt"
  else
      echo ">> 正在使用 pip 安装依赖..."
      pip install -r "${PROJECT_ROOT}/requirements.txt"
  fi
fi

# 4) Export PYTHONPATH
export PYTHONPATH="${PROJECT_ROOT}:${PYTHONPATH:-}"
echo ">> PYTHONPATH 已设置"

# ==========================================
# 2. 大数据服务检查与启动 (Hadoop/HBase)
# ==========================================

echo ">> 正在检查后台服务状态..."

# 检查 NameNode (Hadoop)
if ! jps | grep -q "NameNode"; then
    echo ">> 启动 Hadoop (HDFS)..."
    start-dfs.sh
    echo ">> 等待安全模式退出..."
    hdfs dfsadmin -safemode wait
else
    echo ">> ✅ Hadoop 正在运行"
fi

# 检查 HMaster (HBase)
if ! jps | grep -q "HMaster"; then
    echo ">> 启动 HBase..."
    ~/hbase/bin/start-hbase.sh
else
    echo ">> ✅ HBase Master 正在运行"
fi

# 检查 ThriftServer (Python 接口)
if ! jps | grep -q "ThriftServer"; then
    echo ">> 启动 ThriftServer..."
    ~/hbase/bin/hbase-daemon.sh start thrift
else
    echo ">> ✅ ThriftServer 正在运行"
fi

# ==========================================
# 3. 结束
# ==========================================

echo "------------------------------------------------------------"
echo " 环境准备就绪！"
echo "- 虚拟环境: 已激活"
echo "- 服务状态: Hadoop, HBase, Thrift 均已检查/启动"
echo "------------------------------------------------------------"
