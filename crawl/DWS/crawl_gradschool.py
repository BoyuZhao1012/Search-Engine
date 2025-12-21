import requests
from bs4 import BeautifulSoup
import os
import re
import time
from urllib.parse import urljoin


# 目标 URL 列表（需要根据实际网站结构调整）
urls = [
    'https://gradschool.ustc.edu.cn/',
]

# 基础 URL，用于处理相对路径
base_url = 'https://gradschool.ustc.edu.cn'

# 目标保存路径
save_path = 'cache/gradschool'
os.makedirs(save_path, exist_ok=True)

# 允许的文件扩展名（排除 mp4）
ALLOWED_EXTENSIONS = ['.pdf', '.doc', '.docx', '.xls', '.xlsx', '.zip', '.pptx', '.txt', '.rar', '.7z']

def fetch_page(url):
    """
    获取网页内容并解析为 BeautifulSoup 对象
    """
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36"
        }
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        response.encoding = 'utf-8'
        return BeautifulSoup(response.text, 'html.parser')
    except Exception as e:
        print(f"Failed to fetch page {url}: {e}")
        return None

def clean_filename(filename):
    """
    移除非法字符
    """
    return re.sub(r'[\\/*?:"<>|]', "", filename)

def is_allowed_file(url):
    """
    检查文件扩展名是否允许（排除 mp4）
    """
    url_lower = url.lower()
    # 排除 mp4
    if url_lower.endswith('.mp4'):
        return False
    # 检查是否在允许列表中
    return any(url_lower.endswith(ext) for ext in ALLOWED_EXTENSIONS)

def save_file(file_url, title, save_path):
    """
    下载并保存文件
    """
    try:
        # 检查文件类型
        if not is_allowed_file(file_url):
            print(f"Skipping non-allowed file: {file_url}")
            return
        
        response = requests.get(file_url, stream=True, timeout=30)
        response.raise_for_status()
        
        # 获取文件扩展名
        file_extension = os.path.splitext(file_url)[1].lower()
        if not file_extension:
            file_extension = '.pdf'  # 默认扩展名
        
        # 添加文件扩展名（如果标题没有扩展名）
        if not any(title.lower().endswith(ext) for ext in ALLOWED_EXTENSIONS):
            title = f"{title}{file_extension}"
        
        title = clean_filename(title)
        file_name = os.path.join(save_path, title)
        
        # 如果文件已存在，跳过
        if os.path.exists(file_name):
            print(f"File already exists: {file_name}")
            return
        
        with open(file_name, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        print(f"File saved to {file_name}")
        time.sleep(0.5)  # 避免请求过快
    except Exception as e:
        print(f"Error saving file {title}: {str(e)}")

def parse_detail_page(detail_url):
    """
    解析详情页，提取文件下载链接和标题
    """
    soup = fetch_page(detail_url)
    if soup is None:
        return []
    
    files = []
    # 查找所有可能的文件下载链接
    # 方法1: 查找具有特定属性的 <a> 标签（如 sudyfile-attr）
    file_links = soup.select('a[sudyfile-attr]')
    for file_link in file_links:
        file_url = file_link.get("href", "").strip()
        sudyfile_attr = file_link.get("sudyfile-attr", "")
        title_match = re.search(r"'title':'(.*?)'", sudyfile_attr)
        title = title_match.group(1) if title_match else file_link.text.strip()
        if file_url and is_allowed_file(file_url):
            full_url = urljoin(base_url, file_url) if not file_url.startswith("http") else file_url
            files.append((full_url, title))
    
    # 方法2: 查找直接的文件下载链接
    all_links = soup.select('a[href]')
    for link in all_links:
        href = link.get("href", "").strip()
        if href and is_allowed_file(href):
            title = link.text.strip() or link.get("title", "").strip() or os.path.basename(href)
            full_url = urljoin(base_url, href) if not href.startswith("http") else href
            files.append((full_url, title))
    
    return files

def parse_list_page(url):
    """
    解析列表页，提取文件下载链接或详情页链接
    """
    soup = fetch_page(url)
    if soup is None:
        return []
    
    files = []
    # 查找所有链接
    all_links = soup.select('a[href]')
    print(f"Found {len(all_links)} links on page {url}")
    
    for link in all_links:
        link_url = link.get("href", "").strip()
        title = link.get("title", "").strip() or link.text.strip()
        
        if not link_url:
            continue
        
        # 如果是直接文件下载链接
        if is_allowed_file(link_url):
            full_url = urljoin(base_url, link_url) if not link_url.startswith("http") else link_url
            files.append((full_url, title or os.path.basename(link_url)))
        # 如果是详情页链接（包含 list、detail、view、article 等关键词）
        elif any(keyword in link_url.lower() for keyword in ['list', 'detail', 'view', 'article', 'show', 'info']):
            detail_url = urljoin(base_url, link_url) if not link_url.startswith("http") else link_url
            files.append((detail_url, None))  # 标记为详情页链接
    
    return files

def crawl_site(url):
    """
    爬取列表页并处理文件下载
    """
    print(f"Processing page: {url}")
    items = parse_list_page(url)
    
    for item_url, item_title in items:
        if item_title:  # 如果是直接文件下载链接
            print(f"  Found file: {item_title} -> {item_url}")
            save_file(item_url, item_title, save_path)
        else:  # 如果是详情页链接
            print(f"  Found detail page: {item_url}")
            files = parse_detail_page(item_url)
            for file_url, file_title in files:
                print(f"    Found file in detail page: {file_title} -> {file_url}")
                save_file(file_url, file_title, save_path)

# 主程序
if __name__ == "__main__":
    for url in urls:
        try:
            crawl_site(url)
        except Exception as e:
            print(f"Error crawling {url}: {e}")
        time.sleep(1)  # 页面间延迟
