# test_connection.py
from database.hbase import USTCHBase

def main():
    print("🚀 开始测试 HBase 连接模块...")
    
    try:
        
        with USTCHBase() as db:
            
            # 1. 准备数据
            row_key = b'https://www.ustc.edu.cn/test_git'
            data = {
                b'info:title': b'GitHub Integration Test',
                b'data:content': b'If you see this, the code structure is perfect!'
            }
            
            # 2. 写入
            print("📝 正在写入测试数据...")
            db.put(row_key, data)
            
            # 3. 读取
            print("📖 正在读取刚刚写入的数据...")
            result = db.get(row_key)
            
            if result:
                print("\n✅ 测试成功！读取到的内容如下：")
                for k, v in result.items():
                    print(f"   {k.decode()}: {v.decode()}")
            else:
                print("❌ 读取为空，请检查写入逻辑。")

    except Exception as e:
        print(f"❌ 发生严重错误: {e}")
        print("💡 提示：请检查 jps 看看 ThriftServer 还在不在？")

if __name__ == "__main__":
    main()