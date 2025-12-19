#!/bin/bash

# 设置 Python 环境
# 激活你的 Python 虚拟环境
#conda activate crawl

source .venv/bin/activate
# 定义 crawl 目录
CRAWL_DIR="./crawl"
CACHE_DIR="./cache"

# 函数：从脚本文件中提取 cache 目录名
get_cache_dir() {
    local script_file="$1"
    # 尝试从脚本文件中提取 save_path 的值
    local cache_name=$(grep -oP "save_path\s*=\s*['\"]cache/\K[^'\"]+" "$script_file" | head -1)
    if [ -n "$cache_name" ]; then
        echo "$cache_name"
    else
        # 如果提取失败，从文件名推断（去掉 crawl_ 前缀和 .py 后缀）
        local basename=$(basename "$script_file" .py)
        echo "${basename#crawl_}"
    fi
}

# 函数：检查并执行脚本
check_and_run_script() {
    local script="$1"
    local cache_name=$(get_cache_dir "$script")
    local cache_path="$CACHE_DIR/$cache_name"
    
    if [ -d "$cache_path" ]; then
        echo "跳过 $script (cache 目录 $cache_path 已存在)"
        return 0
    else
        echo "执行 $script"
        python "$script"
        if [ $? -ne 0 ]; then
            echo "脚本 $script 执行失败!"
            exit 1
        fi
    fi
}

# 执行 MMH 目录下的所有 Python 脚本
echo "...开始执行 MMH 目录下的爬虫脚本..."
for script in "$CRAWL_DIR"/MMH/*.py; do
    check_and_run_script "$script"
done

# 执行 ZBY 目录下的所有 Python 脚本
echo "...开始执行 ZBY 目录下的爬虫脚本"
for script in "$CRAWL_DIR"/ZBY/*.py; do
    check_and_run_script "$script"
done

# 执行 DWS 目录下的所有 Python 脚本
echo "...开始执行 DWS 目录下的爬虫脚本"
for script in "$CRAWL_DIR"/DWS/*.py; do
    check_and_run_script "$script"
done

echo "所有爬虫脚本执行完成"
