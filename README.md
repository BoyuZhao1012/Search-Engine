# Search-Engine

中科大文档搜索引擎

## 项目简介

这是一个基于 Flask + HBase + RAG (检索增强生成) 的智能文档搜索引擎，专门用于搜索中科大相关文档和资料。系统集成了传统关键词搜索和 AI 驱动的智能问答功能，支持从 60+ 个中科大官方网站爬取并索引文档。

## 功能特性

### 🔍 搜索功能
- **全文搜索**：基于关键词匹配的文档搜索，支持中文分词
- **相关度排序**：根据匹配度对结果进行智能排序
- **分页支持**：搜索结果支持分页浏览
- **停用词过滤**：自动过滤停用词，提高搜索准确性

### 🤖 AI 智能问答（RAG）
- **检索增强生成**：结合文档检索和 AI 生成，提供精准答案
- **LLM 自我反思**：DeepSeek 模型自动筛选相关文档，过滤无关结果
- **上下文理解**：基于文档内容生成回答，而非通用知识
- **多轮对话**：支持对话历史，可进行深入探讨

### 📚 文档管理
- **分类浏览**：支持按学院/部门分类浏览文档（76+ 个分类）
- **文档预览**：在线预览 PDF、文本文件
- **文档下载**：支持直接下载文档
- **文件信息**：查看文档关键词、高频词等元数据

### 🕷️ 数据采集
- **自动化爬虫**：60+ 个爬虫脚本，覆盖中科大主要网站
- **多格式支持**：支持 PDF、DOC、DOCX、XLS、XLSX、ZIP 等格式
- **智能过滤**：自动排除视频文件（MP4）等大文件
- **增量更新**：支持增量爬取，避免重复下载

### 🎨 用户体验
- **现代化 UI**：美观的 Flask 前端界面
- **响应式设计**：支持移动端和桌面端
- **快速响应**：优化的搜索算法和缓存机制
- **实时反馈**：搜索进度和结果实时显示

## 技术栈

### 后端
- **Flask 3.0** - Web 框架
- **HBase (HappyBase)** - 分布式数据库，存储文档索引
- **DeepSeek API** - 大语言模型，用于 AI 问答
- **OpenAI SDK** - 兼容 OpenAI 格式的 API 客户端
- **Jieba** - 中文分词
- **BeautifulSoup4** - 网页解析
- **scikit-learn** - TF-IDF 向量化，关键词提取
- **PyMuPDF** - PDF 文件处理
- **python-docx** - DOCX 文件处理

### 前端
- **HTML5 + CSS3** - 现代 Web 标准
- **JavaScript (原生)** - 交互逻辑
- **Jinja2** - 模板引擎

### 爬虫
- **Selenium** - 动态网页爬取
- **Requests** - HTTP 请求
- **BeautifulSoup** - HTML 解析

## 项目结构

```
Search-Engine/
├── app/                          # Flask 应用
│   ├── app.py                   # 主应用文件
│   ├── routes.py                # 路由定义
│   ├── search.py                # 搜索功能模块
│   ├── rag.py                   # RAG 引擎（检索增强生成）
│   ├── template_filters.py      # 模板过滤器
│   ├── templates/               # HTML 模板
│   │   ├── index.html          # 首页
│   │   ├── ai_search.html      # AI 搜索页面
│   │   ├── search_results.html # 搜索结果页
│   │   ├── categories_list.html # 分类列表页
│   │   ├── category_results.html # 分类结果页
│   │   ├── preview_text.html   # 文本预览页
│   │   ├── preview_pdf.html    # PDF 预览页
│   │   └── preview_info.html   # 文件信息页
│   └── static/                  # 静态文件
│       ├── css/
│       ├── js/
│       └── images/
├── database/                     # 数据库相关
│   ├── hbase.py                # HBase 操作类
│   ├── const.py                # 配置常量
│   ├── upload2hbase.py         # 数据上传脚本
│   └── utils.py                # 工具函数
├── crawl/                       # 爬虫脚本
│   ├── DWS/                    # 部门网站爬虫（60+ 个脚本）
│   ├── MMH/                    # 门户网站爬虫
│   ├── ZBY/                    # 院系网站爬虫
│   └── crawl.sh                # 批量执行脚本
├── cache/                       # 缓存文件（爬取的文档）
│   ├── cs/                     # 计算机学院
│   ├── bme/                    # 生物医学工程
│   └── ...                     # 76+ 个分类目录
├── search_key/                  # 关键词提取
│   ├── generate_keys.py        # 关键词生成脚本
│   ├── stopwords.txt           # 停用词表
│   └── file_key_info.json      # 关键词数据
├── jxjs.json                    # 分类映射配置
├── run.py                      # 启动脚本
├── requirements.txt            # Python 依赖
└── README.md                   # 项目文档
```

## 快速开始

### 1. 环境要求

- **Python 3.8+**
- **HBase** (需要运行 ThriftServer，端口 9090)
- **Hadoop HDFS** (可选，用于文件存储)
- **Chrome/Chromium** (用于 Selenium 爬虫)

### 2. 安装依赖

```bash
# 克隆项目
git clone <repository-url>
cd Search-Engine

# 安装项目所需环境
bash install.sh

# 激活虚拟环境
# Linux/Mac:
source .venv/bin/activate
# Windows:
.venv\Scripts\activate


### 3. 配置环境变量

创建 `.env` 文件或设置环境变量：

```bash
# DeepSeek API 配置（用于 AI 搜索功能）
export DEEPSEEK_API_KEY="your-api-key-here"
export DEEPSEEK_BASE_URL="https://api.deepseek.com"
export DEEPSEEK_MODEL="deepseek-chat"

# HBase 配置（可选，默认值已在 const.py 中设置）
export HBASE_HOST="localhost"
export HBASE_PORT="9090"
```

### 4. 数据准备

#### 4.1 爬取文档

```bash
# 批量执行爬虫脚本
bash crawl.sh

# 或单独运行某个爬虫
python crawl/DWS/crawl_cs.py
```

#### 4.2 提取关键词

```bash
# 为所有文档提取关键词和高频词
python search_key/generate_keys.py
```

#### 4.3 导入数据到 HBase

```bash
# 上传文档索引到 HBase
python database/upload2hbase.py
```

### 5. 启动服务

```bash
# 确保 HBase 服务正在运行
# 运行启动脚本
python run.py
```

服务器将在 `http://localhost:5000` 启动

### 6. 访问应用

- **首页**: http://localhost:5000
- **AI 搜索**: http://localhost:5000/ai-search
- **搜索页面**: http://localhost:5000/search?q=关键词
- **分类浏览**: http://localhost:5000/categories
- **API 接口**: http://localhost:5000/api/search?q=关键词

## API 接口

### 1. 基础搜索接口

**GET/POST** `/api/search`

**参数**:
- `q` (必需): 搜索关键词
- `page` (可选): 页码，默认 1
- `per_page` (可选): 每页数量，默认 10

**示例**:
```bash
curl "http://localhost:5000/api/search?q=申请表&page=1&per_page=20"
```

**响应**:
```json
{
  "success": true,
  "query": "申请表",
  "total": 25,
  "page": 1,
  "per_page": 20,
  "pages": 2,
  "results": [
    {
      "file_name": "申请表.docx",
      "hdfs_path": "cache/cs/申请表.docx",
      "keywords": ["申请", "表格", "填写"],
      "high_freq_words": ["申请", "填写", "提交"],
      "score": 15.0
    }
  ]
}
```

### 2. AI 智能问答接口

**POST** `/api/ai/search`

**请求体**:
```json
{
  "query": "怎么成为中科大的研究生？",
  "history": [
    {"role": "user", "content": "你好"},
    {"role": "assistant", "content": "你好！有什么可以帮你的吗？"}
  ]
}
```

**参数**:
- `query` (必需): 用户问题
- `history` (可选): 对话历史，用于多轮对话

**响应**:
```json
{
  "success": true,
  "answer": "根据校内文档，成为中科大的研究生需要...",
  "sources": [
    "人工智能与数据科学学院关于调整2025年硕士研究生招生专业的公告.txt"
  ],
  "documents": [
    {
      "file_name": "人工智能与数据科学学院关于调整2025年硕士研究生招生专业的公告.txt",
      "hdfs_path": "cache/saids/人工智能与数据科学学院关于调整2025年硕士研究生招生专业的公告.txt",
      "keywords": ["研究生", "招生", "硕士"],
      "score": 25.0
    }
  ],
  "query": "怎么成为中科大的研究生？"
}
```

**特性**:
- 自动检索 10 个相关文档
- LLM 自我反思筛选出最相关的 5 个文档
- 基于筛选后的文档生成精准回答

### 3. 分类列表接口

**GET** `/api/categories`

**响应**:
```json
{
  "success": true,
  "categories": [
    {
      "en_name": "cs",
      "zh_name": "计算机科学与技术学院"
    },
    {
      "en_name": "bme",
      "zh_name": "生物医学工程学院"
    }
  ]
}
```

### 4. 分类文档接口

**GET** `/api/category/<category>`

**参数**:
- `category`: 分类标识（如 cs、bme）
- `page` (可选): 页码，默认 1
- `per_page` (可选): 每页数量，默认 10

**示例**:
```bash
curl "http://localhost:5000/api/category/cs?page=1&per_page=10"
```

### 5. 文件信息接口

**GET** `/api/file/<file_path>`

**参数**:
- `file_path`: 文件路径（URL 编码）

**响应**:
```json
{
  "success": true,
  "file_name": "申请表.docx",
  "file_path": "cache/cs/申请表.docx",
  "file_size": 24576,
  "file_type": ".docx",
  "modified_time": 1704067200.0,
  "keywords": ["申请", "表格"],
  "high_freq_words": ["申请", "填写"]
}
```

### 6. 文件预览接口

**GET** `/preview/<file_path>`

支持预览的文件类型：
- **文本文件** (.txt, .md): 直接显示内容
- **PDF 文件** (.pdf): 使用浏览器内置 PDF 查看器
- **图片文件** (.jpg, .png, .gif): 直接显示

### 7. 文件下载接口

**GET** `/download/<file_path>`

### 8. 健康检查接口

**GET** `/health`

**响应**:
```json
{
  "status": "ok",
  "message": "Search Engine API is running"
}
```

## 使用说明

### 基础搜索

1. 在首页输入搜索关键词
2. 点击"搜索"按钮或按回车键
3. 查看搜索结果，结果按相关度排序
4. 可以查看每个文档的关键词和高频词
5. 点击文档链接可以预览或下载

### AI 智能问答

1. 访问 `/ai-search` 页面
2. 输入自然语言问题（如"怎么申请奖学金？"）
3. 系统会自动：
   - 检索相关文档
   - 使用 LLM 筛选最相关的文档
   - 基于文档内容生成回答
4. 支持多轮对话，可以深入探讨问题

### 分类浏览

1. 访问 `/categories` 查看所有分类
2. 点击分类名称进入分类详情页
3. 浏览该分类下的所有文档
4. 支持分页浏览

### 开发模式

启动后，Flask 会运行在调试模式（`debug=True`），代码修改后会自动重载。

## 配置说明

### 主要配置（`database/const.py`）

```python
HBASE_HOST = "localhost"        # HBase 主机地址
HBASE_PORT = 9090               # HBase 端口
HBASE_TABLE_NAME = "ustc_docs"  # HBase 表名
SEARCH_TOP_K = 10               # 默认返回结果数量
LOCAL_CACHE_DIR = "cache"       # 本地缓存目录
```

### RAG 配置（`app/rag.py`）

通过环境变量配置：
- `DEEPSEEK_API_KEY`: DeepSeek API 密钥
- `DEEPSEEK_BASE_URL`: API 基础 URL（默认: https://api.deepseek.com）
- `DEEPSEEK_MODEL`: 模型名称（默认: deepseek-chat）

### 爬虫配置

每个爬虫脚本都可以独立配置：
- 目标 URL 列表
- 保存路径（对应 cache 目录）
- 文件类型过滤

## 爬虫使用

### 批量运行爬虫

```bash
# 运行所有爬虫脚本
bash crawl.sh

# 脚本会自动跳过已有缓存目录的网站
```

### 单独运行爬虫

```bash
# 运行单个爬虫
python crawl/DWS/crawl_cs.py

# 爬取的文件会保存到 cache/cs/ 目录
```

### 添加新爬虫

1. 在 `crawl/DWS/` 目录创建新的爬虫脚本
2. 参考现有脚本的格式
3. 设置目标 URL 和保存路径
4. 运行脚本进行测试

### 生成爬虫脚本

项目提供了自动生成脚本工具：

```bash
cd crawl/DWS
python generate_crawlers.py
```

## 数据流程

1. **爬取阶段**: 使用爬虫脚本从网站爬取文档
2. **存储阶段**: 文档保存到 `cache/` 目录，按分类组织
3. **关键词提取**: 使用 TF-IDF 算法提取关键词和高频词
4. **索引阶段**: 将文档信息和关键词上传到 HBase
5. **搜索阶段**: 用户搜索时，从 HBase 检索相关文档

## 常见问题

### 1. 端口被占用

如果 5000 端口被占用，可以修改 `run.py` 中的端口号：

```python
app.run(host='0.0.0.0', port=5001)  # 修改端口号
```

### 2. HBase 连接失败

确保：
- HBase 服务正在运行
- ThriftServer 已启动（`hbase thrift start`）
- 端口 9090 可访问
- 防火墙未阻止连接

### 3. 搜索无结果

检查：
- HBase 中是否有数据（运行 `upload2hbase.py`）
- 搜索关键词是否正确
- HBase 连接是否正常

### 4. AI 搜索不工作

检查：
- DeepSeek API Key 是否正确配置
- 网络连接是否正常
- API 配额是否充足

### 5. 爬虫失败

可能原因：
- 目标网站结构变化
- 网络连接问题
- 文件权限问题

解决：
- 检查目标网站是否可访问
- 查看爬虫日志
- 确保 cache 目录有写权限

### 6. 关键词提取失败

确保：
- `scikit-learn` 已正确安装
- `search_key/stopwords.txt` 文件存在
- 文档格式支持（PDF、DOCX、TXT）

## 性能优化

1. **索引优化**: 使用 HBase 的 RowKey 设计提高查询效率
2. **缓存机制**: 对频繁查询的结果进行缓存
3. **分页加载**: 避免一次加载过多结果
4. **异步处理**: 爬虫和关键词提取可以异步执行

## 安全注意事项

1. **API Key 保护**: 不要将 API Key 提交到版本控制系统
2. **文件访问**: 确保文件路径检查，防止路径遍历攻击
3. **输入验证**: 对所有用户输入进行验证和清理
4. **速率限制**: 对 API 请求进行速率限制

## 贡献指南

欢迎提交 Issue 和 Pull Request！

## 许可证


## 联系方式



## 致谢

- 感谢 DeepSeek 提供强大的 AI 模型
- 感谢中科大各网站提供的丰富文档资源
- 感谢所有贡献者的支持

---

**注意**: 本项目仅用于学习和研究目的。使用爬虫功能时请遵守网站的 robots.txt 和使用条款。
