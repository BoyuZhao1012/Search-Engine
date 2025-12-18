# database/urlcontent.py
from typing import List

class URLContent:
    """封装要存入 HBase 的文档对象"""
    def __init__(self, file_name: str, hdfs_path: str, keywords: List[str], high_freq_words: List[str]):
        self.file_name = file_name
        self.hdfs_path = hdfs_path
        self.keywords = keywords
        self.high_freq_words = high_freq_words

    def to_hbase_dict(self):
        """转为 HappyBase 可接受的字典，Key 必须是 bytes 类型"""
        return {
            b'info:file_name': self.file_name.encode('utf-8'),
            b'info:hdfs_path': self.hdfs_path.encode('utf-8'),
            b'data:keywords': ','.join(self.keywords).encode('utf-8'),
            b'data:high_freq_words': ','.join(self.high_freq_words).encode('utf-8')
        }