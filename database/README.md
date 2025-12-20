# Database 模块说明

`database` 文件夹包含了与 HBase 数据库交互的所有代码，用于存储和检索文档信息。

## 文件说明

### 1. `const.py` - 配置常量
**作用**: 存储所有数据库相关的配置信息

**主要内容**:
- HBase 连接配置（主机、端口、表名）
- HDFS 配置（如果需要）
- 列族定义
- 文件类型定义
- 搜索相关配置

**不需要启动**，只是配置文件。

---

### 2. `hbase.py` - HBase 操作类
**作用**: 封装 HBase 数据库操作

**核心类**: `USTCHBase`
- 使用 Context Manager 模式（`with` 语句）
- 自动管理连接（打开/关闭）
- 提供 `put()` 和 `get()` 方法

**不需要单独启动**，被其他模块导入使用。

**使用示例**:
```python
from database.hbase import USTCHBase

# 写入数据
with USTCHBase() as hbase:
    hbase.put(
        row_key=b'file_path',
        data={b'info:file_name': b'example.docx'}
    )

# 读取数据
with USTCHBase() as hbase:
    result = hbase.get(b'file_path')
```

---

### 3. `urlcontent.py` - 数据封装类
**作用**: 封装要存入 HBase 的文档对象

**核心类**: `URLContent`
- 存储文件名、路径、关键词、高频词
- 提供 `to_hbase_dict()` 方法转换为 HBase 格式

**不需要启动**，只是数据模型类。

---

### 4. `utils.py` - 工具函数
**作用**: 提供日志记录功能

**函数**: `get_logger(name)`
- 创建和配置日志记录器
- 用于记录 HBase 操作日志

**不需要启动**，只是工具函数。

---

### 5. `upload2hbase.py` - 数据上传脚本
**作用**: 将本地 `cache/` 目录下的文件信息上传到 HBase

**功能**:
1. 读取关键词文件 (`search_key/file_key_info.json`)
2. 扫描 `cache/` 目录下的所有文件
3. 将文件信息和关键词存储到 HBase

**需要运行**: ✅ **这个需要执行**

---

## 如何启动/使用

### 前置条件

1. **HBase 服务必须运行**
   ```bash
   # 检查 HBase 是否运行
   jps | grep HMaster
   jps | grep ThriftServer
   
   # 如果没有运行，启动 HBase
   ~/hbase/bin/start-hbase.sh
   ~/hbase/bin/hbase-daemon.sh start thrift
   ```

2. **确保有数据**
   - `cache/` 目录下有爬取的文件
   - `search_key/file_key_info.json` 存在（包含关键词信息）

### 步骤 1: 生成关键词文件（如果还没有）

```bash
cd /home/winston/Search-Engine
source .venv/bin/activate

# 运行关键词生成脚本
python search_key/generate_keys.py
```

这会生成 `search_key/file_key_info.json` 文件。

### 步骤 2: 上传数据到 HBase

```bash
cd /home/winston/Search-Engine
source .venv/bin/activate

# 运行上传脚本
python database/upload2hbase.py
```

**执行过程**:
- 扫描 `cache/` 目录
- 读取每个文件的关键词信息
- 将文件信息存储到 HBase 表 `ustc_docs`

**输出示例**:
```
存储到 HBase: 申请表.docx -> /home/winston/Search-Engine/cache/bme/申请表.docx
存储到 HBase: 培养方案.pdf -> /home/winston/Search-Engine/cache/bme/培养方案.pdf
...
```

### 步骤 3: 测试 HBase 连接（可选）

```bash
python test.py
```

这会测试：
- HBase 连接是否正常
- 能否写入数据
- 能否读取数据

---

## 数据流程

```
1. 爬虫脚本 (crawl/)
   ↓
   下载文件到 cache/ 目录

2. 关键词提取 (search_key/generate_keys.py)
   ↓
   生成 file_key_info.json

3. 上传到 HBase (database/upload2hbase.py)
   ↓
   将文件信息和关键词存储到 HBase

4. 搜索功能 (app/search.py)
   ↓
   从 HBase 读取数据并搜索
```

---

## 常见问题

### Q1: 如何知道 HBase 是否在运行？

```bash
# 检查 Java 进程
jps

# 应该看到：
# - NameNode (Hadoop)
# - HMaster (HBase Master)
# - ThriftServer (HBase Thrift Server)
```

### Q2: 上传数据时出错怎么办？

1. **检查 HBase 连接**
   ```bash
   python test.py
   ```

2. **检查关键词文件是否存在**
   ```bash
   ls -l search_key/file_key_info.json
   ```

3. **检查 cache 目录是否有文件**
   ```bash
   ls cache/
   ```

### Q3: 如何重新上传数据？

直接运行 `upload2hbase.py` 即可，它会覆盖已存在的数据（使用文件路径作为 row_key）。

### Q4: 如何查看 HBase 中的数据？

```bash
# 进入 HBase shell
~/hbase/bin/hbase shell

# 查看表
list

# 扫描表数据（限制 10 行）
scan 'ustc_docs', {LIMIT => 10}

# 退出
exit
```

---

## 重要提示

1. **database 模块不需要"启动"**
   - 它们是被其他模块导入使用的库
   - 只有 `upload2hbase.py` 需要执行（用于上传数据）

2. **必须先有数据才能搜索**
   - 如果 HBase 中没有数据，搜索会返回空结果
   - 需要先运行 `upload2hbase.py` 上传数据

3. **HBase 服务必须运行**
   - 搜索功能依赖 HBase
   - 如果 HBase 没运行，搜索会失败

---

## 快速检查清单

- [ ] HBase 服务运行中（`jps` 能看到 HMaster 和 ThriftServer）
- [ ] `cache/` 目录有文件
- [ ] `search_key/file_key_info.json` 存在
- [ ] 已运行 `python database/upload2hbase.py` 上传数据
- [ ] 可以运行 `python test.py` 测试连接

完成以上步骤后，就可以使用搜索功能了！

