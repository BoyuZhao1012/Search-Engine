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
# 3.5 加载 .env 中的环境变量（如果存在）
# ==========================================
ENV_FILE="${PROJECT_ROOT}/.env"
if [[ -f "${ENV_FILE}" ]]; then
    # set -a 让 source 自动 export 变量
    set -a
    # shellcheck disable=SC1091
    source "${ENV_FILE}"
    set +a
    echo ">> .env 环境变量已加载"
else
    echo ">> 未找到 .env 文件，跳过环境变量加载"
fi

# ==========================================
# 4. BigData 开关（默认不启用）
# ==========================================
: "${ENABLE_BIGDATA:=0}"

if [[ "$ENABLE_BIGDATA" != "1" ]]; then
    echo ">> BigData 未启用（启用方式：ENABLE_BIGDATA=1 source setup.sh）"
    echo "------------------------------------------------------------"
    echo " 环境准备就绪！"
    echo "- 虚拟环境: 已激活"
    echo "- 服务状态: BigData 未启用"
    echo "------------------------------------------------------------"
    return 0 2>/dev/null || exit 0
fi

# ==========================================
# 5. PATH 去重辅助函数
# ==========================================
path_add_once() {
    local path_to_add="$1"
    case ":$PATH:" in
        *":$path_to_add:"*) 
            # 已存在，不添加
            ;;
        *) 
            PATH="$PATH:$path_to_add"
            ;;
    esac
}

# ==========================================
# 6. 加载 Hadoop 环境变量（可选）
# ==========================================

# 检查 Hadoop 环境变量是否已配置
HADOOP_ENV_CONFIGURED=false
if [[ -n "$HADOOP_HOME" ]] && [[ -d "$HADOOP_HOME" ]] && command -v hdfs >/dev/null 2>&1; then
    HADOOP_ENV_CONFIGURED=true
    echo ">> ✅ Hadoop 环境变量已配置 (HADOOP_HOME=$HADOOP_HOME)"
fi

# 如果未配置，且 Hadoop 目录存在，则加载环境变量
if [[ "$HADOOP_ENV_CONFIGURED" == "false" ]] && [[ -d "$HOME/hadoop" ]]; then
    # 设置JAVA_HOME（如果未设置，仅当前 shell 有效，不写文件）
    if [[ -z "$JAVA_HOME" ]]; then
        if [[ -d "/usr/lib/jvm/java-11-openjdk-amd64" ]]; then
            export JAVA_HOME="/usr/lib/jvm/java-11-openjdk-amd64"
        elif [[ -d "/usr/lib/jvm/java-8-openjdk-amd64" ]]; then
            export JAVA_HOME="/usr/lib/jvm/java-8-openjdk-amd64"
        fi
    fi
    
    export HADOOP_HOME="$HOME/hadoop"
    export HADOOP_CONF_DIR="$HADOOP_HOME/etc/hadoop"
    export HADOOP_CLASSPATH="${JAVA_HOME}/lib/tools.jar"
    
    # 使用 path_add_once 避免重复追加
    path_add_once "$HADOOP_HOME/bin"
    path_add_once "$HADOOP_HOME/sbin"
    
    echo ">> Hadoop 环境变量已加载 (JAVA_HOME=$JAVA_HOME)"
elif [[ "$HADOOP_ENV_CONFIGURED" == "false" ]]; then
    echo ">> ⚠️  Hadoop 目录不存在，跳过环境变量配置"
fi

# ==========================================
# 7. 大数据服务检查与启动 (Hadoop/HBase)
# ==========================================

echo ">> 正在检查后台服务状态..."

# 检查 NameNode (Hadoop)
if [[ -n "$HADOOP_HOME" ]] || command -v hdfs >/dev/null 2>&1; then
if ! jps | grep -q "NameNode"; then
    if command -v start-dfs.sh >/dev/null 2>&1; then
    echo ">> 启动 Hadoop (HDFS)..."
    start-dfs.sh
    echo ">> 等待安全模式退出..."
    hdfs dfsadmin -safemode wait
    else
        echo "⚠️  警告: start-dfs.sh 未找到，Hadoop 可能未安装"
        echo "💡 提示: 运行 'bash install_hadoop.sh' 安装 Hadoop"
    fi
else
    echo ">> ✅ Hadoop 正在运行"
fi
else
    echo ">> ⏭️  跳过 Hadoop 启动（Hadoop 未安装或环境变量未配置）"
fi

# 检查 HBase 服务
# 检查 HBase 是否安装（通过检查目录或命令）
HBASE_INSTALLED=false
if [[ -d "$HOME/hbase" ]] && [[ -f "$HOME/hbase/bin/hbase" ]]; then
    HBASE_INSTALLED=true
elif command -v hbase >/dev/null 2>&1; then
    HBASE_INSTALLED=true
fi

if [[ "$HBASE_INSTALLED" == "true" ]]; then
    # 🔧 修复：更智能地处理 HBase 服务状态
    HBASE_ZK_RUNNING=$(jps | grep -q "HQuorumPeer" && echo "yes" || echo "no")
    HBASE_MASTER_RUNNING=$(jps | grep -q "HMaster" && echo "yes" || echo "no")
    HBASE_RS_RUNNING=$(jps | grep -q "HRegionServer" && echo "yes" || echo "no")
    
    # 确定 HBase 安装路径
    if [[ -d "$HOME/hbase" ]]; then
        HBASE_BIN="$HOME/hbase/bin"
    else
        # 尝试从 PATH 中找到 hbase 命令的路径
        HBASE_BIN=$(dirname $(which hbase))
    fi
    
    if [[ "$HBASE_MASTER_RUNNING" == "no" ]]; then
    echo ">> 启动 HBase..."
        
        # 如果部分服务已运行，先停止所有服务，然后统一启动
        if [[ "$HBASE_ZK_RUNNING" == "yes" ]] || [[ "$HBASE_RS_RUNNING" == "yes" ]]; then
            echo ">> 检测到部分 HBase 服务正在运行，正在重新启动..."
            "$HBASE_BIN/stop-hbase.sh" 2>/dev/null || true
            sleep 3
        fi
        
        "$HBASE_BIN/start-hbase.sh"
        sleep 3  # 等待服务启动
else
    echo ">> ✅ HBase Master 正在运行"
        
        # 检查其他组件是否运行
        if [[ "$HBASE_ZK_RUNNING" == "no" ]]; then
            echo ">> ⚠️  警告: ZooKeeper 未运行，正在启动..."
            "$HBASE_BIN/hbase-daemon.sh" start zookeeper
        fi
        if [[ "$HBASE_RS_RUNNING" == "no" ]]; then
            echo ">> ⚠️  警告: RegionServer 未运行，正在启动..."
            "$HBASE_BIN/hbase-daemon.sh" start regionserver
        fi
fi

# 检查 ThriftServer (Python 接口)
if ! jps | grep -q "ThriftServer"; then
    echo ">> 启动 ThriftServer..."
        "$HBASE_BIN/hbase-daemon.sh" start thrift
else
    echo ">> ✅ ThriftServer 正在运行"
    fi
else
    echo ">> ⏭️  跳过 HBase 启动（HBase 未安装）"
fi

# ==========================================
# 8. 结束
# ==========================================

# 动态生成服务状态
SERVICE_STATUS=""
HADOOP_RUNNING=$(jps 2>/dev/null | grep -q "NameNode" && echo "Hadoop" || echo "")
HBASE_RUNNING=$(jps 2>/dev/null | grep -q "HMaster\|HRegionServer" && echo "HBase" || echo "")
THRIFT_RUNNING=$(jps 2>/dev/null | grep -q "ThriftServer" && echo "Thrift" || echo "")

SERVICES=()
[[ -n "$HADOOP_RUNNING" ]] && SERVICES+=("Hadoop")
[[ -n "$HBASE_RUNNING" ]] && SERVICES+=("HBase")
[[ -n "$THRIFT_RUNNING" ]] && SERVICES+=("Thrift")

if [[ ${#SERVICES[@]} -gt 0 ]]; then
    SERVICE_STATUS=$(IFS=", "; echo "${SERVICES[*]}")
    SERVICE_STATUS="已检查/启动: $SERVICE_STATUS"
else
    SERVICE_STATUS="未运行"
fi

echo "------------------------------------------------------------"
echo " 环境准备就绪！"
echo "- 虚拟环境: 已激活"
echo "- 服务状态: $SERVICE_STATUS"
echo "------------------------------------------------------------"