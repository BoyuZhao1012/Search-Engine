# database/hbase.py
import happybase
from .const import HBASE_HOST, HBASE_PORT, HBASE_TABLE_NAME, HBASE_COLUMN_FAMILY
from .utils import get_logger

class USTCHBase:
    """
    封装 HBase 操作类 (Context Manager 模式)
    """
    def __init__(self, host=HBASE_HOST, port=HBASE_PORT):
        self.logger = get_logger('ustc-hbase')
        self.host = host
        self.port = port
        self.connection = None
        self.table = None
        self.table_name = HBASE_TABLE_NAME

    def __enter__(self):
        """进入 with 语句时触发：建立连接"""
        self.logger.info(f"正在连接 HBase ({self.host}:{self.port})...")
        try:
            # 建立连接
            # 增加 protocol 和 transport 参数
            self.connection = happybase.Connection(
                self.host, 
                port=self.port, 
                autoconnect=False,
                compat='0.90'  
            )
            self.connection.open()
            
            # 检查表是否存在，不存在则创建
            tables = self.connection.tables()
            if self.table_name.encode() not in tables:
                self.logger.info(f"表 {self.table_name} 不存在，正在创建...")
                families = {cf: dict() for cf in HBASE_COLUMN_FAMILY}
                self.connection.create_table(self.table_name, families)
            
            self.table = self.connection.table(self.table_name)
            self.logger.info("HBase 连接成功！")
            return self
            
        except Exception as e:
            self.logger.error(f"HBase 连接失败: {e}")
            raise e

    def __exit__(self, exc_type, exc_val, exc_tb):
        """退出 with 语句时触发：关闭连接"""
        if self.connection:
            self.connection.close()
            self.logger.info("HBase 连接已关闭")

    def put(self, row_key: bytes, data: dict):
        """写入数据"""
        if self.table:
            self.table.put(row_key, data)

    def get(self, row_key: bytes):
        """读取数据"""
        if self.table:
            return self.table.row(row_key)
        return None