'''
hdfs的操作总结
by 赵博宇
'''
from hdfs import Client
import os
'''
1 
获取客户端:有两个类（client InsecureClient）
Client:定义了对HDFS的操作，但是创建时无法指定操作的客户端
InsecureClient:Client的子类，在Client功能之上，添加了可以指定操作的用户
注意无论使用什么客户端,都要把url设为HDFS的web UI的地址

'''
#os.environ.setdefault("HADOOP_USER_NAME","root")
# client = Client("http://192.168.10.101:9870") 
# client.makedirs("/py")#要设置操作hadoop的用户

#实例化一个客户端，并且使用指定用户
client=InsecureClient(url="http://192.168.10.101:9870" ,user='root')
client.makedirs("/py_dir")
#ssh root@192.168.10.101 #远程登录
#ls #看目录
#jps :看进程 jps cluster:看节点进程

#hdfs dfs -ls / 或者直接用这个查看hdfs中文件
'''
2 增
'''
#2.1 创建文件夹
client.makedirs("/py")

#2.2 上传文件
client.upload(local_path="1 准备工作.py",hdfs_path="/py")
#hdfs dfs -ls /py 看文件是否上传

#2.3 创建文件，并设置初始内容
client.write(hdfs_path="/py/new_file.txt",data="这里是代码创建的文件内容",overwrite=True,encoding="utf8")
#  如果文件已经存在，overwrite=True覆盖原始内容
#  如果文件已经存在，没有设置overwrite会出错
#hdfs dfs -cat /py/new_file.txt

'''
3 删
'''
# 3.1 删除文件
client.delete("/py/new_file.txt")
#hdfs dfs -ls /py 看文件是否删除

#3.2 删除文件夹
client.delete("/py_dir")
#默认只能删除空文件夹

#要删除非空命令：hdfs dfs -rm -r递归删除
#如果删除非空文件夹，要添加recursive
client.delete("/shell2",recursive=True)
#hdfs dfs -ls / 看文件是否删除

'''
改
'''
#无法改文件内容

#4.1 移动 、命名文件
#改名
client.rename("/shell","shell-2")

'''
5 查
'''
#hdfs dfs -which查指令
#5.1 ls查找目录
list_res=client.list("/")
#以列表存储目录下所有文件名

#5.2 cat 查看文件中所有内容
# res= client.read(hdfs_path="/py/1 准备工作.py")
# print(res) #generator类型
with client.read("/py/1 准备工作.py") as reader:
    print(reader.data.decode("utf8"))#将二进制字节转为汉字

#data将所有内容读取到内存，如果文件过大，可能导致内存溢出，解决：
file_path="/py/1 准备工作.py"
offset=0
length=128 #从0读到128位 128-156 #可能把字切断,该方法几乎不用
file_length=client.status(file_path).get("length")
while offset < file_length:
    with client.read(file_path,offset=offset,length=length) as reader:
        print(reader.data)
        offset +=length

#5.3文件下载
client.download("/shell-2",local_path="./")

#5.3 文件属性查看
print(client.status("/py/1 准备工作.py"))
# strict :True 严格模式 指定文件夹不存在报异常，F
#输出一个字典
#accessTime访问时间 
# blockSize 块大小 
# childrenNum子文件数量 
# filedId文件ID 
#group所属用户组 
#length文件大小 
# modificationTime文件修改时间 
# owner文件所属用户 
# pathSuffix尾缀
# permission权限 
# replicaion 副本数量
# type FILE or DIRECTORY