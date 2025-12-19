#!/usr/bin/env bash
# 项目环境配置脚本：激活环境并启动服务
# Usage: source setup.sh

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_PATH="${PROJECT_ROOT}/.venv"

echo ">> 正在初始化项目环境: ${PROJECT_ROOT}"

# ==========================================
# 1. 检查虚拟环境是否存在
# ==========================================
if [[ ! -d "${VENV_PATH}" ]]; then
    echo "❌ 错误: 虚拟环境不存在！"
    echo "💡 提示: 请先运行 'bash install.sh' 安装环境"
    return 1 2>/dev/null || exit 1
fi

# ==========================================
# 2. 激活 Python 虚拟环境
# ==========================================
source "${VENV_PATH}/bin/activate"
echo ">> 🐍 Python 虚拟环境已激活 (.venv)"

# ==========================================
# 3. 设置 PYTHONPATH
# ==========================================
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
