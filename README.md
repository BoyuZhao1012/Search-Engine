## Search-Engine

中科大文档搜索引擎（USTC Document Search Engine）

### 项目简介

这是一个基于 Flask + HBase + RAG（检索增强生成）的智能文档搜索引擎，专门用于搜索中科大相关文档和资料。系统集成了传统关键词搜索和 AI 驱动的智能问答功能，支持从 34+ 个中科大官方网站爬取并索引文档，涵盖 48 个学院和部门的文档资料。

![主页](figures/主页.png)

---

## 功能特性

### 🔍 传统搜索功能
- **全文搜索**：基于关键词匹配的文档搜索，支持中文分词
- **相关度排序**：根据匹配度对结果进行智能排序
- **分页支持**：搜索结果支持分页浏览
- **停用词过滤**：自动过滤停用词，提高搜索准确性

### 🤖 AI 智能问答（RAG）
- **检索增强生成**：结合文档检索和 AI 生成，提供精准答案
- **LLM 自我反思**：DeepSeek 模型自动从检索的 10 个文档中筛选出最相关的 5 个，过滤无关结果
- **上下文理解**：基于文档内容生成回答，而非通用知识
- **多轮对话**：支持对话历史，可进行深入探讨
- **智能筛选**：使用专门的提示词让 LLM 判断文档相关性，显著提升答案质量

### 📚 文档管理与预览
- **分类浏览**：支持按学院/部门分类浏览文档（48 个分类，分为 5 大组）
  - 教育教学（4 个分类）
  - 院系部门（32 个分类）
  - 研究院所（5 个分类）
  - 行政管理部门（3 个分类）
  - 基础设施与支撑（4 个分类）
- **文档预览**：在线预览 PDF、文本文件
- **文档下载**：支持直接下载文档
- **文件信息**：查看文档关键词、高频词等元数据

### 🕷️ 数据采集
- **自动化爬虫**：34+ 个有效爬虫脚本，覆盖中科大主要网站
- **智能URL处理**：使用 `urllib.parse.urljoin` 正确处理相对路径和绝对路径
- **动态链接识别**：自动识别和下载动态生成的下载链接（如 `download.jsp`）
- **多格式支持**：支持 PDF、DOC、DOCX、XLS、XLSX、ZIP、PPTX、TXT、RAR、7Z 等格式
- **智能过滤**：自动排除视频文件（MP4）等大文件
- **增量更新**：支持增量爬取，避免重复下载
- **错误处理**：自动清理失败的爬虫脚本和空缓存目录

### 🎨 用户体验与界面
- **现代化 UI**：简洁、偏学术风格的前端界面
- **星空背景**：首页与 AI 搜索页使用 Three.js 实现的银河星空背景，支持轻微交互与缩放
- **响应式设计**：支持桌面端和常见移动端分辨率
- **实时反馈**：搜索与 AI 回答状态实时展示，AI 回答采用流式输出效果
- **交互优化**：
  - AI 对话区域滚轮只滚动聊天内容，不影响背景粒子效果
  - AI 输出完成后可以立即继续输入，不会出现「输出完还要等很久才能打字」的问题
  - 文档预览页的「返回」会优先回到上一个页面（搜索结果 / AI 搜索 / 分类列表等），无历史时才回首页

---

## 技术栈

### 后端
- **Flask 3.0** - Web 框架
- **HBase (HappyBase)** - 分布式数据库，存储文档索引
- **DeepSeek API** - 大语言模型，用于 AI 问答
- **OpenAI SDK** - 兼容 OpenAI 格式的 API 客户端
- **python-dotenv** - 环境变量管理，支持 .env 文件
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

---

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
│   ├── DWS/                    # 部门网站爬虫（34+ 个有效脚本）
│   ├── MMH/                    # 门户网站爬虫
│   ├── ZBY/                    # 院系网站爬虫
│   └── crawl.sh                # 批量执行脚本
├── cache/                       # 缓存文件（爬取的文档）
│   ├── cs/                     # 计算机学院
│   ├── bme/                    # 生物医学工程
│   ├── biomed/                 # 生命科学与医学部
│   └── ...                     # 48 个分类目录
├── search_key/                  # 关键词提取
│   ├── generate_keys.py        # 关键词生成脚本
│   ├── stopwords.txt           # 停用词表
│   └── file_key_info.json      # 关键词数据
├── jxjs.json                    # 分类映射配置
├── run.py                      # 启动脚本（自动加载 .env 文件）
├── .env                        # 环境变量配置（需自行创建，不提交到 Git）
├── .env.example                # 环境变量配置示例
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
```

### 3. 配置环境变量

#### 方式一：使用 .env 文件（推荐）

在项目根目录创建 `.env` 文件：

```bash
# DeepSeek API 配置（用于 AI 搜索功能）
DEEPSEEK_API_KEY=your-api-key-here
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat

# HBase 配置（可选，默认值已在 const.py 中设置）
# HBASE_HOST=localhost
# HBASE_PORT=9090
```

**注意**：将 `your-api-key-here` 替换为你的实际 DeepSeek API 密钥。


#### 方式二：使用系统环境变量

如果不想使用 `.env` 文件，也可以直接在系统中设置环境变量：

```bash
# Linux/Mac
export DEEPSEEK_API_KEY="your-api-key-here"
export DEEPSEEK_BASE_URL="https://api.deepseek.com"
export DEEPSEEK_MODEL="deepseek-chat"

# Windows (PowerShell)
$env:DEEPSEEK_API_KEY="your-api-key-here"
$env:DEEPSEEK_BASE_URL="https://api.deepseek.com"
$env:DEEPSEEK_MODEL="deepseek-chat"
```

**提示**：如果未配置 `DEEPSEEK_API_KEY`，AI 搜索功能将使用模拟模式（不会调用真实 API），但仍可正常使用基础搜索功能。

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
# 运行启动脚本（会自动加载 .env 文件中的环境变量）
python run.py
```

**注意**：`run.py` 会自动加载项目根目录下的 `.env` 文件。如果使用系统环境变量，确保在启动前已正确设置。

服务器将在 `http://localhost:5000` 启动

### 6. 访问应用

- **首页**: http://localhost:5000
- **AI 搜索**: http://localhost:5000/ai-search
- **搜索页面**: http://localhost:5000/search?q=关键词
- **分类浏览**: http://localhost:5000/categories
- **API 接口**: http://localhost:5000/api/search?q=关键词



## 使用说明

### 基础搜索

1. 在首页输入搜索关键词
2. 点击"搜索"按钮或按回车键
3. 查看搜索结果，结果按相关度排序
4. 可以查看每个文档的关键词和高频词
5. 点击文档链接可以预览或下载

### AI 智能问答

1. 访问 `/ai-search` 页面  
2. 在底部输入框输入自然语言问题（如“怎么申请奖学金？”、“中科大研究生入学流程是什么？”）  
3. 系统会自动：
   - 判断该问题是否需要检索校内文档（基于一组与「通知 / 政策 / 招生 / 研究生 / 入学」相关的关键词）
   - 如需要检索：从 HBase 中检索若干相关文档，并让 LLM 从中筛选出最相关的一部分
   - 基于筛选后的文档内容生成回答，尽量避免「凭空胡编」
   - 在回答下方展示可点击的文档链接（只展示一次，点击即可预览 / 下载）
4. 支持多轮上下文对话，可以在同一轮中追问或澄清  
5. 对于与文档无关的闲聊/泛知识问题，系统不会附加文档列表，只输出纯 AI 回答  
6. 从 AI 回答中点击文档链接：
   - 会在新标签页打开文档预览页
   - 预览页顶部与中部的「返回」按钮会优先回到 AI 搜索页；若没有历史记录则回到首页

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

通过环境变量配置（推荐使用 `.env` 文件）：

- `DEEPSEEK_API_KEY`: DeepSeek API 密钥（必需，用于 AI 搜索功能）
- `DEEPSEEK_BASE_URL`: API 基础 URL（可选，默认: `https://api.deepseek.com`）
- `DEEPSEEK_MODEL`: 模型名称（可选，默认: `deepseek-chat`）

**配置方式**：
1. **推荐**：在项目根目录创建 `.env` 文件，添加上述配置
2. **备选**：使用系统环境变量（见"快速开始"章节）

**验证配置**：
- 配置正确：AI 搜索会调用真实的 DeepSeek API，生成智能回答
- 未配置或配置错误：系统会使用模拟模式，仍可正常使用基础搜索功能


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



## 数据流程

1. **爬取阶段**: 使用爬虫脚本从网站爬取文档
   - 自动识别详情页和下载链接
   - 处理相对路径和绝对路径
   - 从链接文本提取文件名
2. **存储阶段**: 文档保存到 `cache/` 目录，按分类组织（48 个分类）
3. **清理阶段**: 自动删除失败的爬虫脚本和空缓存目录
4. **关键词提取**: 使用 TF-IDF 算法提取关键词和高频词
5. **索引阶段**: 将文档信息和关键词上传到 HBase
6. **搜索阶段**: 用户搜索时，从 HBase 检索相关文档
7. **AI 增强**: RAG 检索 10 个文档，LLM 筛选后生成基于最相关 5 个文档的答案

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
- **API 密钥配置**：
  - 确认已在 `.env` 文件中配置 `DEEPSEEK_API_KEY`，或设置了系统环境变量
  - 确认 API 密钥格式正确（没有多余的空格或引号）
  - 如果使用 `.env` 文件，确认文件位于项目根目录
- **网络连接**：确认可以访问 `https://api.deepseek.com`
- **API 配额**：确认 DeepSeek API 账户有足够的配额
- **查看日志**：启动应用时查看控制台输出，确认是否成功加载 API 配置

**调试方法**：
1. 检查 `.env` 文件是否存在且格式正确
2. 确认 `python-dotenv` 已安装（`pip install python-dotenv`）
3. 查看应用启动日志，确认 API 客户端是否成功初始化
4. 如果使用模拟模式，会在控制台看到相关提示

### 5. 向量检索 / HuggingFace 模型下载失败

在某些离线或受限网络环境下，访问 `huggingface.co` 可能失败，导致向量检索初始化时间过长甚至阻塞请求。

- 当前策略：
  - 向量模型加载采用「离线优先」模式，默认只尝试加载本地已存在的模型文件
  - 如果本地没有模型或加载失败，将自动回退到**纯关键词检索**，保证请求不会长时间卡住
- 如需在线下载模型：
  - 设置环境变量 `ALLOW_HF_DOWNLOAD=1`
  - 确保服务器可以正常访问 HuggingFace

> 在大多数使用场景下，仅依赖关键词检索 + RAG 逻辑也能获得较好的效果，因此向量检索不是强依赖。

### 6. 爬虫失败

可能原因：
- 目标网站结构变化
- 网络连接问题
- 文件权限问题
- URL 路径解析错误

解决：
- 检查目标网站是否可访问
- 查看爬虫日志，注意 URL 拼接错误
- 确保 cache 目录有写权限
- 检查爬虫脚本中的 `base_url` 和 URL 拼接逻辑
- 如果某个爬虫持续失败，可以删除对应脚本和空缓存目录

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
5. **智能过滤**: 停用词过滤和相关度评分优化搜索准确性
6. **LLM 筛选**: 在生成答案前筛选最相关文档，减少 token 消耗

## 分类说明

系统支持 48 个文档分类，按以下 5 个组别组织：

1. **教育教学** (4 个): 本科生教育、研究生院、研究生教育、少年班学院
2. **院系部门** (32 个): 涵盖各学院和系，如计算机学院、数学科学学院等
3. **研究院所** (5 个): 先进技术研究院、未来技术学院等
4. **行政管理部门** (3 个): 财务处、综合保障部等
5. **基础设施与支撑** (4 个): 网络信息中心、出版社等

所有分类映射仅包含 cache 中实际存在的目录，确保分类列表的准确性。

## 安全注意事项

1. **API Key 保护**: 
   - 使用 `.env` 文件存储 API Key（已添加到 `.gitignore`）
   - **绝对不要**将 API Key 提交到版本控制系统
   - 不要将 API Key 硬编码在代码中
   - 定期轮换 API Key，确保安全
2. **文件访问**: 确保文件路径检查，防止路径遍历攻击
3. **输入验证**: 对所有用户输入进行验证和清理
4. **速率限制**: 对 API 请求进行速率限制，避免超出 API 配额


## 贡献指南

欢迎提交 Issue 和 Pull Request！


## 许可证

本项目采用 MIT 许可证。

## 联系方式

如有问题或建议，请通过以下方式联系：
- 提交 Issue
- 发送 Pull Request

## 致谢

- 感谢 DeepSeek 提供强大的 AI 模型
- 感谢中科大各网站提供的丰富文档资源
- 感谢所有贡献者的支持

---

**注意**: 本项目仅用于学习和研究目的。使用爬虫功能时请遵守网站的 robots.txt 和使用条款。
