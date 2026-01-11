#!/bin/bash
# 快速检查 HBase 状态

echo "=========================================="
echo "HBase 状态检查"
echo "=========================================="
echo ""

# 1. 检查进程
echo "1. Java 进程:"
if command -v jps >/dev/null 2>&1; then
    jps_output=$(jps 2>/dev/null)
    
    if echo "$jps_output" | grep -q "HMaster"; then
        pid=$(echo "$jps_output" | grep "HMaster" | awk '{print $1}')
        echo "   ✅ HMaster (PID: $pid)"
    else
        echo "   ❌ HMaster 未运行"
    fi
    
    if echo "$jps_output" | grep -q "HRegionServer"; then
        pid=$(echo "$jps_output" | grep "HRegionServer" | awk '{print $1}')
        echo "   ✅ HRegionServer (PID: $pid)"
    else
        echo "   ❌ HRegionServer 未运行"
    fi
    
    if echo "$jps_output" | grep -q "ThriftServer"; then
        pid=$(echo "$jps_output" | grep "ThriftServer" | awk '{print $1}')
        echo "   ✅ ThriftServer (PID: $pid)"
    else
        echo "   ❌ ThriftServer 未运行（必需）"
    fi
else
    echo "   ⚠️  jps 命令不可用"
fi

echo ""

# 2. 检查端口
echo "2. 端口监听:"
check_port() {
    local port=$1
    if command -v netstat >/dev/null 2>&1; then
        netstat -tln 2>/dev/null | grep -q ":$port " && return 0
    elif command -v ss >/dev/null 2>&1; then
        ss -tln 2>/dev/null | grep -q ":$port " && return 0
    fi
    return 1
}

if check_port 9090; then
    echo "   ✅ ThriftServer (9090) 正在监听"
else
    echo "   ❌ ThriftServer (9090) 未监听（必需）"
fi

if check_port 16000; then
    echo "   ✅ HBase Master (16000) 正在监听"
else
    echo "   ⚠️  HBase Master (16000) 未监听"
fi

echo ""

# 3. 测试连接
echo "3. HBase 连接测试:"
cd "$(dirname "$0")" || exit 1
if [ -f .venv/bin/activate ]; then
    source .venv/bin/activate >/dev/null 2>&1
fi

python3 << 'PYEOF'
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from database.hbase import USTCHBase
    
    with USTCHBase() as hbase:
        if not hbase.table:
            print("   ❌ 表不存在或连接失败")
            sys.exit(1)
        
        # 统计数据
        count = sum(1 for _ in hbase.table.scan())
        if count == 0:
            print("   ✅ 连接成功，但表中没有数据")
            print("   💡 需要运行: python3 database/upload2hbase.py")
        else:
            print(f"   ✅ 连接成功！表中有 {count} 条数据")
except ConnectionRefusedError:
    print("   ❌ 连接被拒绝（ThriftServer 未运行）")
    print("   💡 启动命令: ENABLE_BIGDATA=1 source setup.sh")
    sys.exit(1)
except Exception as e:
    print(f"   ❌ 连接失败: {e}")
    sys.exit(1)
PYEOF

echo ""
echo "=========================================="
