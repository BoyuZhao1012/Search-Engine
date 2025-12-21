# Search-Engine

中科大文档搜索引擎

## 项目简介

这是一个基于 Flask + HBase + RAG (检索增强生成) 的智能文档搜索引擎，专门用于搜索中科大相关文档和资料。系统集成了传统关键词搜索和 AI 驱动的智能问答功能，支持从 34+ 个中科大官方网站爬取并索引文档，涵盖 48 个学院和部门的文档资料。

![主页](figures/主页.png)

## 功能特性

### 🔍 搜索功能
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

### 📚 文档管理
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
   - 从 HBase 检索 10 个相关文档
   - 使用 DeepSeek LLM 进行自我反思，筛选出最相关的 5 个文档
   - 基于筛选后的文档内容生成精准回答
   - 显示答案来源文档列表
4. 支持多轮对话，可以深入探讨问题
5. 每次回答都会显示引用的文档，便于验证答案来源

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
- 基础 URL（用于处理相对路径）

**重要提示**：
- 所有爬虫脚本已统一使用 `urllib.parse.urljoin` 处理 URL 拼接，避免路径错误
- 支持识别动态下载链接（如包含 `download`、`attach` 等关键词的链接）
- 自动从链接文本中提取文件名和扩展名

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

### 爬虫维护

```bash
# 查看爬虫脚本数量
ls crawl/DWS/crawl_*.py | wc -l

# 查看缓存分类数量
find cache -mindepth 1 -maxdepth 1 -type d | wc -l

# 查找空的缓存目录（失败的爬虫）
find cache -mindepth 1 -maxdepth 1 -type d -empty
```

**注意事项**：
- 空的缓存目录对应的爬虫脚本通常表示爬取失败
- 可以手动删除失败的爬虫脚本和对应的空缓存目录
- 确保爬虫脚本中的 `base_url` 正确，并使用 `urljoin` 处理相对路径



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
- DeepSeek API Key 是否正确配置
- 网络连接是否正常
- API 配额是否充足

### 5. 爬虫失败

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

1. **API Key 保护**: 不要将 API Key 提交到版本控制系统
2. **文件访问**: 确保文件路径检查，防止路径遍历攻击
3. **输入验证**: 对所有用户输入进行验证和清理
4. **速率限制**: 对 API 请求进行速率限制

## 项目更新日志

### 最新更新

- ✅ 优化 URL 拼接逻辑，使用 `urllib.parse.urljoin` 正确处理相对路径
- ✅ 增强动态下载链接识别能力（支持 `download.jsp` 等格式）
- ✅ 实现 LLM 自我反思机制，从 10 个检索文档中筛选出最相关的 5 个
- ✅ 优化分类映射，仅保留 cache 中实际存在的 48 个分类
- ✅ 自动清理失败的爬虫脚本和空缓存目录
- ✅ 改进分类浏览页面，按 5 大组别组织显示
- ✅ 增强文件下载功能，支持从链接文本提取文件名

## 贡献指南

欢迎提交 Issue 和 Pull Request！

### 贡献步骤

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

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
