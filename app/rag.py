"""
RAG (Retrieval-Augmented Generation) 模块
结合文档检索和AI生成
"""
import os
import re
from typing import List, Dict, Optional
from app.search import search_documents
from app.hybrid_search import hybrid_search
from openai import OpenAI
from database.const import LOCAL_CACHE_DIR


class RAGEngine:
    """RAG引擎：检索增强生成"""
    
    def __init__(self):
        """初始化RAG引擎"""
        # 这里可以配置LLM API（OpenAI, 本地模型等）
        # DeepSeek API 配置
        self.llm_api_key = os.getenv('DEEPSEEK_API_KEY', '')
        self.llm_base_url = os.getenv('DEEPSEEK_BASE_URL', 'https://api.deepseek.com')
        self.llm_model = os.getenv('DEEPSEEK_MODEL', 'deepseek-chat')
        # 如果没有配置API， 则使用模拟实现
        self.use_mock = not bool(self.llm_api_key) or OpenAI is None
        #初始化 OpenAI 客户端
        if not self.use_mock and OpenAI:
            self.client = OpenAI(
                api_key = self.llm_api_key,
                base_url = self.llm_base_url
            )
        else:
            self.client = None
    
    def _get_llm_client(self, api_key: str = None):
        """
        获取OpenAI客户端
        优先使用传入的API key，否则使用类中的client
        
        Args:
            api_key: 可选的API key（如果提供，创建临时客户端）
            
        Returns:
            OpenAI客户端，如果无法创建则返回None
        """
        if api_key:
            # 使用传入的API key创建临时客户端
            try:
                return OpenAI(
                    api_key=api_key,
                    base_url=self.llm_base_url
                )
            except Exception as e:
                print(f"使用传入的API key创建客户端失败: {e}")
                return None
        else:
            # 使用类中的client
            return self.client
    
    def retrieve_documents(self, query: str, top_k: int = 5) -> List[Dict]:
        """
        检索相关文档
        
        Args:
            query: 用户查询
            top_k: 返回前k个最相关的文档
            
        Returns:
            相关文档列表
        """
        # 根据配置决定使用哪种检索模式：
        # - keyword: 仅关键词检索（保持原有行为）
        # - vector: 仅向量检索（基于 chunk 向量映射回文档）
        # - hybrid: 关键词 + 向量混合（并行召回 + 融合排序）
        import os
        mode = os.getenv('HYBRID_SEARCH_MODE', 'keyword').lower()

        if mode == 'keyword':
            # 保持原来的关键词检索逻辑
            search_result = search_documents(query, limit=top_k, page=1, per_page=top_k)
            docs = search_result.get('results', [])
        elif mode in ('vector', 'hybrid'):
            # 使用 Hybrid Search 层（内部会并行调用 keyword/vector，并根据 mode 行为）
            docs = hybrid_search(query, top_k=top_k, mode=mode)
        else:
            # 非法配置时回退到关键词检索
            search_result = search_documents(query, limit=top_k, page=1, per_page=top_k)
            docs = search_result.get('results', [])

        # 可选：对已经融合好的文档做 rerank，仅改变排序，不改变召回集合
        if self._should_use_reranker():
            return self._rerank_documents(query, docs)
        return docs

    def _read_document_content(self, hdfs_path: str, max_length: int = 500) -> str:
        """
        读取文档的实际内容
        
        Args:
            hdfs_path: 文档路径（可能是相对路径或绝对路径）
            max_length: 最大读取长度（字符数），默认500字符
        
        Returns:
            文档内容摘要（如果读取失败返回空字符串）
        """
        if not hdfs_path:
            return ""
        
        try:
            # 1. 处理路径：将 | 替换为 /，并解码 URL 编码
            import urllib.parse
            file_path = urllib.parse.unquote(hdfs_path.replace('|', '/'))
            
            # 2. 确定完整路径
            if os.path.isabs(file_path):
                # 如果是绝对路径，直接使用
                full_path = file_path
            else:
                # 如果是相对路径，相对于 cache 目录
                full_path = os.path.abspath(os.path.join(LOCAL_CACHE_DIR, file_path))
            
            # 3. 安全检查：确保路径在允许的目录内
            cache_dir = os.path.abspath(LOCAL_CACHE_DIR)
            if not full_path.startswith(cache_dir):
                return ""  # 路径不安全，返回空
            
            # 4. 检查文件是否存在
            if not os.path.exists(full_path):
                return ""  # 文件不存在，返回空
            
            # 5. 根据文件类型读取内容
            file_ext = os.path.splitext(full_path)[1].lower()
            
            if file_ext in ['.txt', '.md']:
                # 文本文件：直接读取
                with open(full_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read(max_length * 2)  # 多读一些，后面会截断
                    # 截断到指定长度
                    if len(content) > max_length:
                        content = content[:max_length] + "..."
                    return content.strip()
            
            elif file_ext in ['.pdf']:
                # PDF 文件：尝试提取文本（需要 PyMuPDF）
                try:
                    import fitz  # PyMuPDF
                    doc = fitz.open(full_path)
                    text = ""
                    for page_num in range(min(3, len(doc))):  # 只读前3页
                        page = doc[page_num]
                        text += page.get_text()
                        if len(text) >= max_length:
                            break
                    doc.close()
                    if len(text) > max_length:
                        text = text[:max_length] + "..."
                    return text.strip()
                except Exception as e:
                    return f"[PDF文件，无法提取文本内容]"
            
            elif file_ext in ['.docx']:
                # Word 文档：尝试提取文本（需要 python-docx）
                try:
                    from docx import Document
                    doc = Document(full_path)
                    text = ""
                    for paragraph in doc.paragraphs[:20]:  # 只读前20段
                        text += paragraph.text + "\n"
                        if len(text) >= max_length:
                            break
                    if len(text) > max_length:
                        text = text[:max_length] + "..."
                    return text.strip()
                except Exception as e:
                    return f"[Word文档，无法提取文本内容]"
            
            else:
                # 其他文件类型：返回提示
                return f"[文件类型 {file_ext}，无法直接读取文本内容]"
        
        except Exception as e:
            # 读取失败，返回空字符串（不抛出异常，避免影响整体流程）
            print(f"读取文档内容失败 {hdfs_path}: {e}")
            return ""
    def build_context(self, documents: List[Dict]) -> str:
        """
        构建上下文文本（增强版：包含文档实际内容）
        
        Args:
            documents: 检索到的文档列表
            
        Returns:
            格式化的上下文文本
        """
        if not documents:
            return "未找到相关文档。"
        
        context_parts = []
        for i, doc in enumerate(documents, 1):
            file_name = doc.get('file_name', '未知文件')
            hdfs_path = doc.get('hdfs_path', '')
            keywords = doc.get('keywords', [])
            
            # 读取文档实际内容（前500字符）
            doc_content = self._read_document_content(hdfs_path, max_length=500)
            
            # 构建文档上下文
            doc_info = f"文档{i}: {file_name}\n"
            doc_info += f"路径: {hdfs_path}\n"
            doc_info += f"关键词: {', '.join(keywords[:5])}\n"
            
            # 如果有文档内容，添加到上下文
            if doc_content:
                doc_info += f"内容摘要:\n{doc_content}\n"
            else:
                doc_info += "内容摘要: [无法读取文档内容]\n"
            
            context_parts.append(doc_info)
        
        return "\n".join(context_parts)
    
    def generate_response(self, query: str, context: str, conversation_history: List[Dict] = None, api_key: str = None) -> Dict:
        """
        生成AI回答
        
        Args:
            query: 用户问题
            context: 检索到的文档上下文
            conversation_history: 对话历史（用于多轮对话）
            
        Returns:
            包含回答和引用的字典
        """
        if self.use_mock and not api_key:
            # 模拟模式：返回基于上下文的简单回答（只有在没有API key且没有传入API key时）
            return self._mock_generate(query, context)
        else:
            # 实际LLM调用
            llm_client = self._get_llm_client(api_key)
            return self._llm_generate(query, context, conversation_history, llm_client)
    
    def _mock_generate(self, query: str, context: str) -> Dict:
        """
        模拟生成回答（用于测试）
        
        实际使用时应该替换为真实的LLM API调用
        """
        # 如果上下文为空，说明这是不需要检索文档的问题，直接回答
        if not context or context.strip() == "":
            # 直接回答，不涉及文档检索
            query_lower = query.lower().strip()
            
            if '你是什么' in query_lower or '你是谁' in query_lower or '你是什么模型' in query_lower:
                answer = "我是中科大校内文档搜索AI助手，基于DeepSeek模型。我可以帮你查找和回答关于中科大校内文档的问题。"
            elif '你能做什么' in query_lower or '你的功能' in query_lower:
                answer = "我可以帮你：\n1. 搜索中科大校内相关文档\n2. 根据文档内容回答你的问题\n3. 提供文档的详细信息和链接\n4. 进行多轮对话，深入探讨相关问题"
            elif '你好' in query_lower:
                answer = "你好！我是AI搜索助手，可以帮你查找中科大校内文档相关信息。有什么我可以帮你的吗？"
            else:
                # 通用回答
                answer = f"关于「{query}」这个问题，我目前处于模拟模式，无法提供详细的回答。\n\n如果你配置了DeepSeek API，我可以为你提供更智能的回答。\n\n如果是关于中科大校内文档的问题，我可以帮你检索相关文档。"
            
            return {
                'answer': answer,
                'sources': [],
                'context_used': False
            }
        
        # 有上下文：基于文档回答
        # 提取文档来源
        sources = []
        documents_found = False
        for line in context.split('\n'):
            if line.startswith('文档'):
                documents_found = True
                parts = line.split(': ')
                if len(parts) > 1:
                    doc_name = parts[1].split('\n')[0]
                    if doc_name and doc_name != '未知文件':
                        sources.append(doc_name)
        
        # 根据是否找到文档生成不同的回答
        if not documents_found or "未找到相关文档" in context:
            # 没有找到文档时的回答
            answer = f"关于「{query}」这个问题，我在当前的校内文档库中没有找到直接相关的文档。\n\n"
            answer += "建议你可以：\n"
            answer += "1. 尝试使用不同的关键词重新搜索\n"
            answer += "2. 浏览分类页面查找相关文档\n"
            answer += "3. 如果这是关于学校政策或流程的问题，可以咨询相关部门\n"
            answer += "4. 尝试将问题拆分，使用更具体的关键词搜索"
        else:
            # 找到文档时的回答
            doc_count = len(sources)
            answer = f"根据校内文档库，我找到了与「{query}」相关的{doc_count}个文档。\n\n"
            
            # 列出找到的文档
            if sources:
                answer += "相关文档包括：\n"
                for i, source in enumerate(sources[:5], 1):
                    answer += f"{i}. {source}\n"
                answer += "\n"
            
            answer += "这些文档可能包含你需要的信息。你可以点击文档链接查看详细内容，或者告诉我你想了解的具体方面，我可以帮你进一步查找。"
        
        return {
            'answer': answer,
            'sources': sources[:5],  # 最多返回5个来源
            'context_used': documents_found
        }
    
    def _llm_generate_with_reflection(self, query: str, context: str, conversation_history: List[Dict] = None, llm_client = None) -> Dict:
        """
        使用经过LLM筛选后的文档生成回答（改进版：明确说明只使用相关文档）
        
        Args:
            query: 用户问题
            context: 文档上下文（已经过LLM筛选，只包含相关文档）
            conversation_history: 对话历史
        """
        if not llm_client:
            llm_client = self._get_llm_client()
        if not llm_client:
            return self._mock_generate(query, context)
        
        try:
            # 构建系统提示词
            system_prompt = "你是一个中科大校内文档搜索助手。以下文档已经经过相关性筛选，都是与用户问题相关的。请根据这些文档信息回答用户的问题。如果文档中没有相关信息，请诚实说明。"
            
            # 构建消息列表
            messages = [
                {"role": "system", "content": system_prompt}
            ]
            
            # 添加对话历史（最近3轮）
            if conversation_history:
                for msg in conversation_history[-3:]:
                    role = msg.get('role', 'user')
                    content = msg.get('content', '')
                    if role in ['user', 'assistant']:
                        messages.append({"role": role, "content": content})
            
            # 添加当前查询（使用改进的 prompt）
            user_content = f"""用户的问题是：{query}

以下是经过相关性筛选后的文档信息（这些都是与问题相关的文档）：
{context}

请根据上述文档信息回答用户的问题。请忽略不相关的文档，只利用相关的文档来回答。如果所有文档都不相关，请回答不知道。"""
            
            messages.append({"role": "user", "content": user_content})

            # 调用LLM API
            response = llm_client.chat.completions.create(
                model=self.llm_model,
                messages=messages,
                temperature=0.7,
                max_tokens=1000,
                stream=False
            )

            # 提取回答
            answer = response.choices[0].message.content.strip()
            
            # 提取文档来源
            sources = []
            documents_found = False
            if context and context.strip() and "未找到相关文档" not in context:
                for line in context.split('\n'):
                    if line.startswith('文档'):
                        documents_found = True
                        parts = line.split(': ')
                        if len(parts) > 1:
                            doc_name = parts[1].split('\n')[0]
                            if doc_name and doc_name != '未知文件':
                                sources.append(doc_name)

            return {
                'answer': answer,
                'sources': sources[:5],
                'context_used': documents_found
            }
        except Exception as e:
            print(f"LLM API 调用错误: {e}")
            import traceback
            traceback.print_exc()
            # 退回模拟模式
            return self._mock_generate(query, context)
    
    def _llm_generate(self, query: str, context: str, conversation_history: List[Dict] = None, llm_client = None) -> Dict:
        """
        调用真实LLM生成回答
        
        Args:
            query: 用户问题
            context: 文档上下文（如果为空，则直接回答，不基于文档）
            conversation_history: 对话历史
        """
        if not llm_client:
            llm_client = self._get_llm_client()
        if not llm_client:
            return self._mock_generate(query, context)
        
        try:
            # 构建系统提示词
            if context and context.strip() and "未找到相关文档" not in context:
                # 有文档上下文：基于文档回答
                system_prompt = "你是一个中科大校内文档搜索助手。请根据提供的文档信息回答用户的问题。如果文档中没有相关信息，请诚实说明。"
            else:
                # 无文档上下文：直接回答（通用AI助手模式）
                system_prompt = "你是一个友好的AI助手，可以帮助用户回答各种问题。"
            
            # 构建消息列表
            messages = [
                {"role": "system", "content": system_prompt}
            ]
            
            # 添加对话历史（最近3轮）
            if conversation_history:
                for msg in conversation_history[-3:]:
                    role = msg.get('role', 'user')
                    content = msg.get('content', '')
                    if role in ['user', 'assistant']:
                        messages.append({"role": role, "content": content})
            
            # 添加当前查询
            if context and context.strip() and "未找到相关文档" not in context:
                # 有文档上下文：包含文档信息
                user_content = f"## 相关文档信息：\n{context}\n\n## 用户问题：\n{query}\n\n请根据上述文档信息回答用户的问题。"
            else:
                # 无文档上下文：直接回答问题
                user_content = query
            
            messages.append({"role": "user", "content": user_content})

            # 调用LLM API
            response = llm_client.chat.completions.create(
                model = self.llm_model,
                messages = messages,
                temperature = 0.7,
                max_tokens = 1000,
                stream = False
            )

            # 提取回答
            answer = response.choices[0].message.content.strip()
            
            # 提取文档来源（仅当有文档上下文时）
            sources = []
            documents_found = False
            if context and context.strip() and "未找到相关文档" not in context:
                for line in context.split('\n'):
                    if line.startswith('文档'):
                        documents_found = True
                        parts = line.split(': ')
                        if len(parts) > 1:
                            doc_name = parts[1].split('\n')[0]
                            if doc_name and doc_name != '未知文件':
                                sources.append(doc_name)

            return {
                'answer': answer,
                'sources': sources[:5],
                'context_used': documents_found
            }
        except Exception as e:
            print(f"LLM API 调用错误: {e}")
            import traceback
            traceback.print_exc()
            # 退回模拟模式
            return self._mock_generate(query, context)
    
    def _llm_generate_stream(self, query: str, context: str, conversation_history: List[Dict] = None, llm_client = None):
        """
        调用真实LLM流式生成回答（yield 文本增量）。
        仅返回回答文本增量，不返回sources/documents，方便前端逐字显示。
        """
        if not llm_client:
            llm_client = self._get_llm_client()
        if not llm_client:
            # 没有可用客户端时，退回模拟模式，一次性yield完整回答
            mock = self._mock_generate(query, context)
            yield mock.get('answer', '')
            return

        # 构建系统提示词，与 _llm_generate 保持一致
        if context and context.strip() and "未找到相关文档" not in context:
            system_prompt = "你是一个中科大校内文档搜索助手。请根据提供的文档信息回答用户的问题。如果文档中没有相关信息，请诚实说明。"
        else:
            system_prompt = "你是一个友好的AI助手，可以帮助用户回答各种问题。"

        messages = [
            {"role": "system", "content": system_prompt}
        ]

        if conversation_history:
            for msg in conversation_history[-3:]:
                role = msg.get('role', 'user')
                content = msg.get('content', '')
                if role in ['user', 'assistant']:
                    messages.append({"role": role, "content": content})

        if context and context.strip() and "未找到相关文档" not in context:
            user_content = f"## 相关文档信息：\n{context}\n\n## 用户问题：\n{query}\n\n请根据上述文档信息回答用户的问题。"
        else:
            user_content = query

        messages.append({"role": "user", "content": user_content})

        try:
            stream_resp = llm_client.chat.completions.create(
                model=self.llm_model,
                messages=messages,
                temperature=0.7,
                max_tokens=1000,
                stream=True
            )

            for chunk in stream_resp:
                delta = getattr(chunk.choices[0], "delta", None)
                if not delta:
                    continue
                piece = getattr(delta, "content", None)
                if piece:
                    yield piece
        except Exception as e:
            print(f"LLM 流式API 调用错误: {e}")
            import traceback
            traceback.print_exc()
            # 出错时退回一次性生成
            fallback = self._mock_generate(query, context)
            yield fallback.get('answer', '')
    def _build_prompt(self, query: str, context: str, conversation_history: List[Dict] = None) -> str:
        """
        构建LLM提示词
        
        Args:
            query: 用户问题
            context: 文档上下文
            conversation_history: 对话历史
            
        Returns:
            完整的提示词
        """
        prompt_parts = [
            "你是一个中科大校内文档搜索助手。请根据提供的文档信息回答用户的问题。",
            "\n## 相关文档信息：\n",
            context,
            "\n## 用户问题：\n",
            query,
            "\n## 回答要求：\n",
            "1. 基于提供的文档信息回答",
            "2. 如果文档中没有相关信息，请诚实说明",
            "3. 回答要准确、简洁、有帮助",
            "4. 可以引用具体的文档名称"
        ]
        
        if conversation_history:
            prompt_parts.insert(1, "\n## 对话历史：\n")
            for msg in conversation_history[-3:]:  # 只使用最近3轮对话
                role = "用户" if msg.get('role') == 'user' else "助手"
                prompt_parts.insert(-6, f"{role}: {msg.get('content', '')}\n")
        
        return "\n".join(prompt_parts)
    
    def _needs_document_retrieval(self, query: str) -> bool:
        """
        判断问题是否需要检索文档
        
        Args:
            query: 用户问题
            
        Returns:
            True 如果需要检索文档，False 否则（直接使用LLM回答）
        """
        query_lower = query.lower().strip()
        
        # 关于AI自身、通用对话等不需要检索的关键词
        no_retrieval_keywords = [
            '你是什么', '你是谁', '你叫什么', '你是什么模型', '你是什么ai',
            '你能做什么', '你的功能', '你的能力', '你能帮我', '你会什么',
            '介绍自己', '自我介绍', '你来自哪里',
            '你好', '谢谢', '再见', '拜拜',
            '今天天气', '现在几点', '今天是',
            '帮我写', '帮我生成', '帮我创作',  # 创作类问题
            '解释一下', '什么是', '告诉我',  # 通用知识问题（如果与文档无关）
        ]
        
        # 需要检索的关键词（关于学校、文档、政策、招生等）
        retrieval_keywords = [
            '中科大', '科大', '学校', '校内', '校园',
            '文档', '文件', '资料', '通知', '公告', '检索', '搜索',
            '申请', '流程', '政策', '规定', '制度', '办法', '指南',
            '奖学金', '学生证', '图书馆', '食堂', '宿舍',
            '课程', '选课', '考试', '成绩', '毕业',
            '研究生', '硕士', '博士', '招生', '考研', '入学', '录取', '保研',
        ]
        
        # 如果包含需要检索的关键词，返回True
        for keyword in retrieval_keywords:
            if keyword in query_lower:
                return True
        
        # 如果包含不需要检索的关键词，返回False
        for keyword in no_retrieval_keywords:
            if keyword in query_lower:
                return False
        
        # 默认：如果问题很短（少于5个字），可能是对话类问题，不检索
        if len(query.strip()) < 5:
            return False
        
        # 其余情况，如果既没有命中“需要检索”的关键词，也没有明确说明与校内文档相关，
        # 则认为是与文档无关的一般对话/知识问答 → 不检索文档。
        #（也就是说：只有显式包含 retrieval_keywords 时才会触发文档检索）
        return False
    
    def _llm_reflect_and_filter(self, query: str, documents: List[Dict], llm_client = None) -> List[Dict]:
        """
        LLM 自我反思：判断哪些文档真正相关，过滤掉不相关的文档
        
        Args:
            query: 用户查询
            documents: 检索到的文档列表（最多10个）
            
        Returns:
            筛选后的相关文档列表（最多5个）
        """
        if not llm_client:
            llm_client = self._get_llm_client()
        if not documents or not llm_client:
            # 如果没有文档或没有 LLM 客户端，直接返回原列表
            return documents[:5] if documents else []
        
        try:
            # 构建文档列表字符串
            doc_list_text = ""
            for i, doc in enumerate(documents, 1):
                file_name = doc.get('file_name', '未知文件')
                hdfs_path = doc.get('hdfs_path', '')
                keywords = doc.get('keywords', [])
                
                # 读取文档实际内容（前500字符）
                doc_content = self._read_document_content(hdfs_path, max_length=500)
                
                doc_list_text += f"{i}. 文档名称: {file_name}\n"
                doc_list_text += f"   关键词: {', '.join(keywords[:5])}\n"
                if doc_content:
                    doc_list_text += f"   内容摘要: {doc_content[:300]}\n"  # 缩短内容摘要
                doc_list_text += "\n"
            
            # 构建自我反思的 prompt
            reflection_prompt = f"""用户的问题是：{query}

这里有 {len(documents)} 个搜索结果：
{doc_list_text}

请判断哪些结果与问题真正相关？请忽略不相关的文档，只利用相关的文档来回答用户的问题。如果所有文档都不相关，请回答"都不相关"。

请按照以下格式回答：
相关文档编号: 1, 3, 5
（只输出文档编号，用逗号分隔，最多5个。如果都不相关，请回答"都不相关"）"""

            # 调用 LLM 进行反思
            messages = [
                {"role": "system", "content": "你是一个文档相关性判断助手。请仔细分析用户问题和文档内容，只选择真正相关的文档。"},
                {"role": "user", "content": reflection_prompt}
            ]
            
            response = llm_client.chat.completions.create(
                model=self.llm_model,
                messages=messages,
                temperature=0.3,  # 降低温度，提高判断准确性
                max_tokens=200,
                stream=False
            )
            
            llm_answer = response.choices[0].message.content.strip()
            
            # 解析 LLM 的回复，提取相关文档编号
            if "都不相关" in llm_answer or "都不相关" in llm_answer.lower():
                return []
            
            # 尝试从回复中提取数字
            numbers = re.findall(r'\d+', llm_answer)
            if not numbers:
                # 如果无法解析，返回所有文档（保守策略）
                return documents[:5]
            
            # 提取相关文档编号（1-indexed）
            relevant_indices = []
            for num_str in numbers:
                try:
                    idx = int(num_str) - 1  # 转换为 0-indexed
                    if 0 <= idx < len(documents):
                        relevant_indices.append(idx)
                except ValueError:
                    continue
            
            # 如果找到相关文档，返回它们（最多5个）
            if relevant_indices:
                relevant_docs = [documents[i] for i in relevant_indices[:5]]
                return relevant_docs
            else:
                # 如果无法解析，返回前5个（保守策略）
                return documents[:5]
                
        except Exception as e:
            print(f"LLM 自我反思错误: {e}")
            import traceback
            traceback.print_exc()
            # 出错时返回前5个文档（保守策略）
            return documents[:5]
    
    
    def _should_use_reranker(self) -> bool:
        """
        判断是否启用 reranker 层（只对已召回的文档做重排，不参与召回）。
        默认关闭，通过环境变量 RERANKER_ENABLED 控制：
        - '1' / 'true' / 'yes'（忽略大小写）表示开启
        """
        import os
        flag = os.getenv('RERANKER_ENABLED', '0').strip().lower()
        return flag in ('1', 'true', 'yes')
    
    def _rerank_documents(self, query: str, documents: List[Dict]) -> List[Dict]:
        """
        使用 cross-encoder 风格的 LLM 作为 reranker：
        - 只对 hybrid_search / 关键词检索返回的 top_k 文档进行重排
        - 只改变排序，不改变召回的文档集合
        - 输入对为 (query, chunk_text)，其中 chunk_text 为文档内容摘要
        """
        if not documents:
            return documents
        
        llm_client = self._get_llm_client()
        if not llm_client:
            # 没有可用 LLM 客户端时，保持原排序不变
            return documents
        
        try:
            # 为每个文档构建一个简短的内容片段，用于 cross-encoder 打分
            doc_blocks = []
            for idx, doc in enumerate(documents, 1):
                file_name = doc.get('file_name', '未知文件')
                hdfs_path = doc.get('hdfs_path', '')
                # 复用现有的内容读取逻辑，避免重复实现
                snippet = self._read_document_content(hdfs_path, max_length=400)
                if not snippet:
                    snippet = f"[无内容摘要，仅标题可用]"
                block = (
                    f"文档编号: {idx}\n"
                    f"标题: {file_name}\n"
                    f"片段: {snippet}\n"
                )
                doc_blocks.append(block)
            
            docs_text = "\n\n".join(doc_blocks)
            
            # 构建 rerank 提示词：要求模型对每个文档给出 0-1 的相关性分数
            system_prompt = (
                "你是一个文档相关性排序助手。"
                "请根据用户查询与文档片段之间的语义匹配程度，为每个文档打一个 0 到 1 之间的小数分数，"
                "1 表示非常相关，0 表示完全不相关。"
            )
            
            user_content = f"""用户查询：
{query}

候选文档（每个包含标题和正文片段）：
{docs_text}

请只输出评分结果，每行一个文档，格式严格为：
文档编号: <数字>, 分数: <0到1之间的小数>
例如：
文档编号: 1, 分数: 0.85
文档编号: 2, 分数: 0.10
...
不要输出任何其他说明性文字。"""
            
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content}
            ]
            
            response = llm_client.chat.completions.create(
                model=self.llm_model,
                messages=messages,
                temperature=0.0,
                max_tokens=500,
                stream=False
            )
            
            answer = response.choices[0].message.content.strip()
            
            # 解析 LLM 返回的“文档编号: x, 分数: y”列表
            import re
            pattern = re.compile(r"文档编号:\s*(\d+)\s*,\s*分数:\s*([0-1](?:\.\d+)?|\.\d+)")
            scores_by_idx = {}
            for line in answer.splitlines():
                m = pattern.search(line)
                if not m:
                    continue
                idx_str, score_str = m.groups()
                try:
                    idx = int(idx_str)
                    score = float(score_str)
                except ValueError:
                    continue
                if 1 <= idx <= len(documents):
                    # 截断到 [0, 1]
                    score = max(0.0, min(1.0, score))
                    scores_by_idx[idx - 1] = score  # 转为 0-based index
            
            if not scores_by_idx:
                # 解析失败时，保持原顺序
                return documents
            
            # 为每个文档附加 rerank_score，并按该分数重新排序
            indexed_docs = list(enumerate(documents))  # (idx, doc)
            indexed_docs.sort(
                key=lambda x: scores_by_idx.get(x[0], 0.0),  # 默认 0 分
                reverse=True
            )
            
            reranked_docs = []
            for idx, doc in indexed_docs:
                doc_copy = dict(doc)
                doc_copy['rerank_score'] = scores_by_idx.get(idx, 0.0)
                reranked_docs.append(doc_copy)
            
            return reranked_docs
        
        except Exception as e:
            print(f"Reranker 重排出错: {e}")
            import traceback
            traceback.print_exc()
            # 出错时回退到原始排序
            return documents
    
    def rag_search(self, query: str, conversation_history: List[Dict] = None, top_k: int = 10, api_key: str = None) -> Dict:
        """
        RAG搜索：检索+LLM自我反思+生成（或直接生成）
        
        Args:
            query: 用户查询
            conversation_history: 对话历史
            top_k: 检索文档数量（默认10，经过LLM筛选后最多返回5个相关文档）
            
        Returns:
            包含回答、来源、检索文档的字典
        """
        # 判断是否需要检索文档
        if not self._needs_document_retrieval(query):
            # 不需要检索：直接使用LLM回答（不传文档上下文）
            response = self.generate_response(query, "", conversation_history, api_key)
            return {
                'answer': response['answer'],
                'sources': [],
                'documents': [],
                'query': query
            }
        
        # 需要检索：执行RAG流程
        # 1. 检索相关文档（检索10个）
        all_documents = self.retrieve_documents(query, top_k=top_k)
        
        # 2. LLM 自我反思：筛选出真正相关的文档（最多5个）
        # 获取LLM客户端（优先使用传入的API key，否则使用类中的client）
        llm_client = self._get_llm_client(api_key)
        if all_documents and llm_client:
            # 只有在有 LLM 客户端时才进行自我反思
            filtered_documents = self._llm_reflect_and_filter(query, all_documents, llm_client)
        else:
            # 没有 LLM 客户端或没有文档，直接使用前5个
            filtered_documents = all_documents[:5] if all_documents else []
        
        # 3. 如果没有相关文档，返回提示
        if not filtered_documents:
            return {
                'answer': f"关于「{query}」这个问题，我在校内文档库中检索了多个文档，但经过分析后，没有找到与您的问题真正相关的文档。\n\n建议您可以：\n1. 尝试使用不同的关键词重新搜索\n2. 将问题拆分，使用更具体的关键词\n3. 浏览分类页面查找相关文档",
                'sources': [],
                'documents': [],
                'query': query
            }
        
        # 4. 使用筛选后的文档构建上下文
        context = self.build_context(filtered_documents)
        
        # 5. 生成回答（使用改进的 prompt，明确说明只使用相关文档）
        response = self._llm_generate_with_reflection(query, context, conversation_history, llm_client)
        
        # 6. 返回结果
        return {
            'answer': response['answer'],
            'sources': response['sources'],
            'documents': filtered_documents,  # 返回筛选后的文档用于前端显示
            'query': query
        }

    def rag_search_stream(self, query: str, conversation_history: List[Dict] = None, top_k: int = 10, api_key: str = None):
        """
        RAG 流式搜索：检索 + LLM 自我反思 + 流式生成回答。
        只流式输出回答文本，不返回sources/documents，由前端负责逐字显示。
        """
        # 判断是否需要检索文档
        if not self._needs_document_retrieval(query):
            context = ""
        else:
            # 需要检索：复用现有检索+过滤逻辑
            all_documents = self.retrieve_documents(query, top_k=top_k)

            llm_client = self._get_llm_client(api_key)
            if all_documents and llm_client:
                filtered_documents = self._llm_reflect_and_filter(query, all_documents, llm_client)
            else:
                filtered_documents = all_documents[:5] if all_documents else []

            if not filtered_documents:
                # 没有相关文档时，直接给出提示文本
                yield f"关于「{query}」这个问题，我在校内文档库中没有找到真正相关的文档。\n建议尝试使用不同的关键词或更具体的问题描述。"
                return

            context = self.build_context(filtered_documents)

        llm_client = self._get_llm_client(api_key)
        for piece in self._llm_generate_stream(query, context, conversation_history, llm_client):
            if piece:
                yield piece


# 全局RAG引擎实例
rag_engine = RAGEngine()

