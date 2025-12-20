# Search-Engine

中科大文档搜索引擎

## 项目简介

这是一个基于 Flask + HBase 的文档搜索引擎，用于搜索中科大相关文档和资料。

## 功能特性

- 🔍 全文搜索：基于关键词匹配的文档搜索
- 📊 相关度排序：根据匹配度对结果进行排序
- 🎨 现代化 UI：美观的 Flask 前端界面
- ⚡ 快速响应：优化的搜索算法
- 📱 响应式设计：支持移动端和桌面端

## 技术栈

### 后端
- Flask 3.0 - Web 框架
- HBase (HappyBase) - 分布式数据库
- Jieba - 中文分词
- BeautifulSoup4 - 网页解析

### 前端
- HTML5 + CSS3
- JavaScript (原生)
- Jinja2 模板引擎

## 项目结构

```
Search-Engine/
├── app/                    # Flask 应用
│   ├── app.py             # 主应用文件
│   ├── search.py          # 搜索功能模块
│   ├── template_filters.py # 模板过滤器
│   ├── templates/         # HTML 模板
│   │   ├── index.html     # 首页
│   │   └── search_results.html # 搜索结果页
│   └── static/            # 静态文件
│       ├── css/
│       │   └── style.css
│       └── js/
│           └── main.js
├── database/              # 数据库相关
│   ├── hbase.py          # HBase 操作类
│   └── const.py          # 配置常量
├── crawl/                 # 爬虫脚本
├── cache/                 # 缓存文件
├── run.py                # 启动脚本
└── requirements.txt      # Python 依赖
```

## 快速开始

### 1. 环境要求

- Python 3.8+
- HBase (需要运行 ThriftServer)
- Hadoop HDFS (可选)

### 2. 安装依赖

```bash
# 创建虚拟环境
python3 -m venv .venv

# 激活虚拟环境
source .venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

### 3. 启动服务

```bash
# 确保 HBase 服务正在运行
# 运行启动脚本
python run.py
```

服务器将在 `http://localhost:5000` 启动

### 4. 访问应用

- 首页: http://localhost:5000
- 搜索页面: http://localhost:5000/search?q=关键词
- API 接口: http://localhost:5000/api/search?q=关键词

## API 接口

### 搜索接口

**GET** `/api/search`

**参数**:
- `q` (必需): 搜索关键词
- `limit` (可选): 返回结果数量，默认 10

**示例**:
```bash
curl "http://localhost:5000/api/search?q=申请表&limit=20"
```

**响应**:
```json
{
  "success": true,
  "query": "申请表",
  "total": 5,
  "results": [
    {
      "file_name": "申请表.docx",
      "hdfs_path": "/path/to/file",
      "keywords": ["申请", "表格"],
      "high_freq_words": ["申请", "填写"],
      "score": 15.0
    }
  ]
}
```

### 健康检查

**GET** `/health`

**响应**:
```json
{
  "status": "ok",
  "message": "Search Engine API is running"
}
```

详细 API 文档请查看 [API_DOCUMENTATION.md](API_DOCUMENTATION.md)

## 使用说明

### 搜索功能

1. 在首页输入搜索关键词
2. 点击"搜索"按钮或按回车键
3. 查看搜索结果，结果按相关度排序
4. 可以查看每个文档的关键词和高频词

### 开发模式

启动后，Flask 会运行在调试模式（debug=True），代码修改后会自动重载。

## 配置说明

主要配置在 `database/const.py` 中：

- `HBASE_HOST`: HBase 主机地址（默认 localhost）
- `HBASE_PORT`: HBase 端口（默认 9090）
- `HBASE_TABLE_NAME`: HBase 表名（默认 ustc_docs）
- `SEARCH_TOP_K`: 默认返回结果数量（默认 10）

## 常见问题

### 1. 端口被占用

如果 5000 端口被占用，可以修改 `run.py` 或 `app/app.py` 中的端口号。

### 2. HBase 连接失败

确保：
- HBase 服务正在运行
- ThriftServer 已启动
- 端口 9090 可访问

### 3. 搜索无结果

检查：
- HBase 中是否有数据
- 搜索关键词是否正确
- HBase 连接是否正常

## 贡献指南

欢迎提交 Issue 和 Pull Request！

## 许可证

[添加许可证信息]

## 联系方式

[添加联系方式]
