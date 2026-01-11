#!/bin/bash
# HBase 状态检查脚本

echo "=========================================="
echo "HBase 服务状态检查"
echo "=========================================="
echo ""

# 1. 检查 Java 进程
echo "1. Java 进程状态:"
if command -v jps >/dev/null 2>&1; then
    HBASE_PROCESSES=$(jps 2>/dev/null | grep -E "HMaster|HRegionServer|ThriftServer|HQuorumPeer")
    if [[ -n "$HBASE_PROCESSES" ]]; then
        echo "$HBASE_PROCESSES" | while read -r line; do
            echo "   ✅ $line"
        done
    else
        echo "   ❌ 未找到 HBase 相关进程"
    fi
else
    echo "   ⚠️  jps 命令不可用（可能需要安装 Java）"
fi

echo ""

# 2. 检查端口监听
echo "2. 端口监听状态:"
check_port() {
    local port=$1
    local name=$2
    if command -v netstat >/dev/null 2>&1; then
        if netstat -tln 2>/dev/null | grep -q ":$port "; then
            echo "   ✅ $name (端口 $port): 正在监听"
            return 0
        fi
    elif command -v ss >/dev/null 2>&1; then
        if ss -tln 2>/dev/null | grep -q ":$port "; then
            echo "   ✅ $name (端口 $port): 正在监听"
            return 0
        fi
    fi
    echo "   ❌ $name (端口 $port): 未监听"
    return 1
}

check_port 9090 "ThriftServer"
check_port 16000 "HBase Master"
check_port 16010 "HBase Web UI"
check_port 16020 "HBase RegionServer"
check_port 2181 "ZooKeeper"

echo ""

# 3. 测试连接
echo "3. HBase 连接测试:"
python3 << 'EOF'
import sys
sys.path.insert(0, '.')
try:
    from database.hbase import USTCHBase
    from database.const import HBASE_HOST, HBASE_PORT
    
    print(f"   正在连接 {HBASE_HOST}:{HBASE_PORT}...")
    with USTCHBase() as hbase:
        if hbase.table:
            print(f"   ✅ 连接成功！表 '{hbase.table_name}' 存在")
            try:
                count = sum(1 for _ in hbase.table.scan())
                print(f"   ✅ 表中数据行数: {count}")
            except Exception as e:
                print(f"   ⚠️  无法扫描表: {e}")
        else:
            print(f"   ⚠️  连接成功，但表不存在（将在首次使用时创建）")
except ConnectionRefusedError as e:
    print(f"   ❌ 连接被拒绝: {e}")
    print(f"   💡 请确保 ThriftServer 正在运行: ~/hbase/bin/hbase-daemon.sh start thrift")
except Exception as e:
    print(f"   ❌ 连接失败: {e}")
    sys.exit(1)
EOF

echo ""
echo "=========================================="
