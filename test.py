#!/usr/bin/env python3
"""
HBase 连接测试脚本
检查服务状态并测试连接
"""
import sys
import subprocess
import socket
from database.hbase import USTCHBase
from database.const import HBASE_HOST, HBASE_PORT

def check_color_support():
    """检查终端是否支持颜色"""
    return hasattr(sys.stdout, 'isatty') and sys.stdout.isatty()

# 颜色支持
GREEN = '\033[92m' if check_color_support() else ''
RED = '\033[91m' if check_color_support() else ''
YELLOW = '\033[93m' if check_color_support() else ''
BLUE = '\033[94m' if check_color_support() else ''
RESET = '\033[0m' if check_color_support() else ''

def print_success(msg):
    print(f"{GREEN}✅ {msg}{RESET}")

def print_error(msg):
    print(f"{RED}❌ {msg}{RESET}")

def print_warning(msg):
    print(f"{YELLOW}⚠️  {msg}{RESET}")

def print_info(msg):
    print(f"{BLUE}ℹ️  {msg}{RESET}")

def check_port(host, port, timeout=2):
    """检查端口是否开放"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((host, port))
        sock.close()
        return result == 0
    except Exception as e:
        print_error(f"检查端口时出错: {e}")
        return False

def check_jps_processes():
    """检查 Java 进程状态"""
    print("\n" + "="*60)
    print("📋 步骤 1: 检查 Java 进程状态")
    print("="*60)
    
    try:
        result = subprocess.run(['jps'], capture_output=True, text=True, timeout=5)
        if result.returncode != 0:
            print_error("无法运行 jps 命令，请确保 Java 已安装")
            return {'thrift_available': False, 'all_required': False}
        
        output = result.stdout
        processes = {}
        
        # 检查关键进程（分为必需和重要）
        process_status = {
            'HMaster': {'running': False, 'required': False, 'pid': None},
            'HQuorumPeer': {'running': False, 'required': True, 'pid': None},
            'HRegionServer': {'running': False, 'required': True, 'pid': None},
            'ThriftServer': {'running': False, 'required': True, 'pid': None}  # ThriftServer 是连接必需的
        }
        
        for line in output.strip().split('\n'):
            if line.strip():
                parts = line.split()
                if len(parts) >= 2:
                    pid = parts[0]
                    name = ' '.join(parts[1:])
                    processes[name] = pid
                    
                    for proc_name in process_status:
                        if proc_name in name:
                            process_status[proc_name]['running'] = True
                            process_status[proc_name]['pid'] = pid
        
        # 打印状态
        thrift_available = process_status['ThriftServer']['running']
        all_required = all(proc['running'] for proc in process_status.values() if proc['required'])
        
        for proc_name, status in process_status.items():
            if status['running']:
                print_success(f"{proc_name} 正在运行 (PID: {status['pid']})")
            elif status['required']:
                print_error(f"{proc_name} 未运行")
            else:
                print_warning(f"{proc_name} 未运行（可选，但建议运行）")
        
        # 显示其他进程（如果有）
        other_processes = {k: v for k, v in processes.items() 
                          if not any(proc in k for proc in process_status.keys())}
        if other_processes:
            print_info(f"其他 Java 进程: {', '.join(other_processes.keys())}")
        
        return {'thrift_available': thrift_available, 'all_required': all_required}
        
    except subprocess.TimeoutExpired:
        print_error("jps 命令超时")
        return False
    except FileNotFoundError:
        print_error("jps 命令未找到，请确保 Java 已安装并添加到 PATH")
        return False
    except Exception as e:
        print_error(f"检查进程时出错: {e}")
        return False

def check_ports():
    """检查端口监听状态"""
    print("\n" + "="*60)
    print("📋 步骤 2: 检查端口监听状态")
    print("="*60)
    
    ports_to_check = {
        'ZooKeeper': (HBASE_HOST, 2181, True),
        'HBase Master': (HBASE_HOST, 16000, False),
        'HBase Web UI': (HBASE_HOST, 16010, False),
        'HBase RegionServer': (HBASE_HOST, 16020, False),
        'HBase ThriftServer': (HBASE_HOST, HBASE_PORT, True),  # 必需
    }
    
    thrift_available = False
    all_required_ok = True
    
    for name, (host, port, required) in ports_to_check.items():
        is_listening = check_port(host, port)
        if is_listening:
            print_success(f"{name} 端口 {port} 正在监听")
            if name == 'HBase ThriftServer':
                thrift_available = True
        else:
            if required:
                print_error(f"{name} 端口 {port} 未监听（必需）")
                all_required_ok = False
            else:
                print_warning(f"{name} 端口 {port} 未监听（可选）")
    
    return {'thrift_available': thrift_available, 'all_required': all_required_ok}

def test_hbase_connection():
    """测试 HBase 连接"""
    print("\n" + "="*60)
    print("📋 步骤 3: 测试 HBase 连接")
    print("="*60)
    
    print_info(f"尝试连接到 HBase ({HBASE_HOST}:{HBASE_PORT})...")
    
    try:
        with USTCHBase() as db:
            print_success("HBase 连接成功！")
            
            # 检查表
            print_info("检查表状态...")
            try:
                tables = db.connection.tables()
                table_name_bytes = db.table_name.encode()
                if table_name_bytes in tables:
                    print_success(f"表 '{db.table_name}' 存在")
                else:
                    print_warning(f"表 '{db.table_name}' 不存在（将在首次写入时自动创建）")
            except Exception as e:
                print_error(f"检查表时出错: {e}")
                return False
            
            return True
            
    except ConnectionRefusedError:
        print_error(f"连接被拒绝: 无法连接到 {HBASE_HOST}:{HBASE_PORT}")
        print_warning("请确保 ThriftServer 正在运行: ~/hbase/bin/hbase-daemon.sh start thrift")
        return False
    except Exception as e:
        print_error(f"HBase 连接失败: {e}")
        print_warning("请检查:")
        print_warning("  1. HBase 服务是否正在运行")
        print_warning("  2. ThriftServer 是否已启动")
        print_warning("  3. 端口配置是否正确")
        return False

def test_read_write():
    """测试读写操作"""
    print("\n" + "="*60)
    print("📋 步骤 4: 测试读写操作")
    print("="*60)
    
    test_row_key = b'__test_connection__'
    test_data = {
        b'info:test': b'test_value',
        b'data:timestamp': str(int(__import__('time').time())).encode()
    }
    
    try:
        with USTCHBase() as db:
            # 写入测试
            print_info("写入测试数据...")
            db.put(test_row_key, test_data)
            print_success("写入成功")
            
            # 读取测试
            print_info("读取测试数据...")
            result = db.get(test_row_key)
            
            if result:
                print_success("读取成功")
                print_info("读取到的数据:")
                for k, v in result.items():
                    print(f"  {k.decode()}: {v.decode()}")
                
                # 验证数据
                if b'info:test' in result and result[b'info:test'] == b'test_value':
                    print_success("数据验证通过")
                    
                    # 清理测试数据
                    print_info("清理测试数据...")
                    db.table.delete(test_row_key)
                    print_success("测试数据已清理")
                    return True
                else:
                    print_error("数据验证失败：读取的数据与写入的不一致")
                    return False
            else:
                print_error("读取失败：未返回数据")
                return False
                
    except Exception as e:
        print_error(f"读写测试失败: {e}")
        import traceback
        print_info("详细错误信息:")
        traceback.print_exc()
        return False

def main():
    """主函数"""
    print("\n" + "="*60)
    print("🚀 HBase 连接测试脚本")
    print("="*60)
    
    results = {
        '进程状态': False,
        '端口监听': False,
        '连接测试': False,
        '读写操作': False
    }
    
    # 步骤 1: 检查进程
    process_status = check_jps_processes()
    results['进程状态'] = process_status['all_required']
    
    # 步骤 2: 检查端口
    port_status = check_ports()
    results['端口监听'] = port_status['all_required']
    
    # 步骤 3: 测试连接（只要 ThriftServer 可用就尝试连接）
    thrift_available = process_status['thrift_available'] or port_status['thrift_available']
    
    if thrift_available:
        print("\n" + "="*60)
        print("ℹ️  ThriftServer 可用，继续测试连接...")
        print("="*60)
        results['连接测试'] = test_hbase_connection()
        
        # 步骤 4: 测试读写
        if results['连接测试']:
            results['读写操作'] = test_read_write()
    else:
        print_warning("\n⚠️  跳过连接测试：ThriftServer 不可用")
        print_warning("   请确保 ThriftServer 正在运行")
    
    # 总结
    print("\n" + "="*60)
    print("📊 测试结果总结")
    print("="*60)
    
    # 如果连接测试通过，即使某些服务未运行也算部分成功
    connection_works = results['连接测试'] and results['读写操作']
    
    for test_name, passed in results.items():
        if passed:
            print_success(f"{test_name}: 通过")
        else:
            if connection_works and test_name in ['进程状态', '端口监听']:
                print_warning(f"{test_name}: 部分服务未运行（但不影响连接）")
        else:
            print_error(f"{test_name}: 失败")
    
    # 总体状态
    print("\n" + "="*60)
    if connection_works:
        if results['进程状态'] and results['端口监听']:
            print_success("🎉 所有测试通过！HBase 连接完全正常。")
            return 0
        else:
            print_warning("⚠️  连接测试通过，但部分服务未运行。")
            print_warning("   建议运行 'source setup.sh' 启动所有服务以获得最佳性能。")
        return 0
    else:
        print_error("❌ 连接测试失败，请检查上述错误信息。")
        print("\n💡 故障排除建议:")
        print("  1. 运行 'source setup.sh' 启动所有服务")
        print("  2. 检查服务状态: jps")
        print("  3. 手动启动 ThriftServer: ~/hbase/bin/hbase-daemon.sh start thrift")
        if not process_status['thrift_available']:
            print("  4. 启动 HMaster: ~/hbase/bin/hbase-daemon.sh start master")
        print("  5. 查看日志: tail -f ~/hbase/logs/hbase-*-thrift-*.out")
        return 1

if __name__ == "__main__":
    sys.exit(main())

