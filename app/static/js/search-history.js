// 搜索历史功能
(function() {
    const STORAGE_KEY = 'search_history';
    const MAX_HISTORY = 10;

    // 获取搜索历史
    function getSearchHistory() {
        try {
            const history = localStorage.getItem(STORAGE_KEY);
            return history ? JSON.parse(history) : [];
        } catch (e) {
            console.error('获取搜索历史失败:', e);
            return [];
        }
    }

    // 保存搜索历史
    function saveSearchHistory(query) {
        if (!query || query.trim() === '') return;
        
        try {
            let history = getSearchHistory();
            
            // 移除重复项（如果存在）
            history = history.filter(item => item !== query.trim());
            
            // 添加到开头
            history.unshift(query.trim());
            
            // 限制最多10条
            history = history.slice(0, MAX_HISTORY);
            
            // 保存到localStorage
            localStorage.setItem(STORAGE_KEY, JSON.stringify(history));
        } catch (e) {
            console.error('保存搜索历史失败:', e);
        }
    }

    // 显示搜索历史
    function showSearchHistory() {
        const searchInput = document.getElementById('searchInput');
        const historyContainer = document.getElementById('searchHistory');
        
        if (!searchInput || !historyContainer) return;

        const history = getSearchHistory();
        const currentValue = searchInput.value.trim().toLowerCase();
        
        // 如果有输入值，过滤匹配的历史记录
        let filteredHistory = history;
        if (currentValue) {
            filteredHistory = history.filter(item => 
                item.toLowerCase().includes(currentValue)
            );
        }
        
        // 构建HTML结构（Bing风格）
        let html = '<div class="search-history-header">搜索历史</div>';
        html += '<div class="search-history-list">';
        
        if (filteredHistory.length === 0) {
            if (history.length === 0) {
                html += '<div class="search-history-empty">暂无搜索历史</div>';
            } else {
                html += '<div class="search-history-empty">未找到匹配的搜索历史</div>';
            }
        } else {
            filteredHistory.forEach(item => {
                const escapedItem = item.replace(/"/g, '&quot;').replace(/'/g, '&#39;');
                html += `
                    <div class="search-history-item" data-query="${escapedItem}">
                        <svg class="search-history-item-icon" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor">
                            <path d="M11.99 2C6.47 2 2 6.48 2 12s4.47 10 9.99 10C17.52 22 22 17.52 22 12S17.52 2 11.99 2zM12 20c-4.42 0-8-3.58-8-8s3.58-8 8-8 8 3.58 8 8-3.58 8-8 8zm.5-13H11v6l5.25 3.15.75-1.23-4.5-2.67z"/>
                        </svg>
                        <span class="search-history-item-text">${item}</span>
                        <span class="search-history-item-delete" data-delete-query="${escapedItem}" title="删除">
                            <svg focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor">
                                <path d="M19 6.41L17.59 5 12 10.59 6.41 5 5 6.41 10.59 12 5 17.59 6.41 19 12 13.41 17.59 19 19 17.59 13.41 12z"/>
                            </svg>
                        </span>
                    </div>
                `;
            });
        }
        
        html += '</div>';
        historyContainer.innerHTML = html;
        historyContainer.style.display = 'block';

        // 绑定点击事件（点击项时搜索）
        const items = historyContainer.querySelectorAll('.search-history-item');
        items.forEach(item => {
            item.addEventListener('click', function(e) {
                // 如果点击的是删除按钮，不触发搜索
                if (e.target.closest('.search-history-item-delete')) {
                    return;
                }
                const query = this.getAttribute('data-query');
                searchInput.value = query;
                hideSearchHistory();
                
                // 触发搜索
                const form = searchInput.closest('form');
                if (form) {
                    form.submit();
                }
            });
        });

        // 绑定删除按钮事件
        const deleteButtons = historyContainer.querySelectorAll('.search-history-item-delete');
        deleteButtons.forEach(button => {
            button.addEventListener('click', function(e) {
                const query = this.getAttribute('data-delete-query');
                deleteHistoryItem(query, e);
            });
        });
    }

    // 删除单个历史记录
    function deleteHistoryItem(query, e) {
        if (e) {
            e.stopPropagation(); // 阻止事件冒泡，避免触发搜索
        }
        try {
            let history = getSearchHistory();
            history = history.filter(item => item !== query);
            localStorage.setItem(STORAGE_KEY, JSON.stringify(history));
            showSearchHistory();
        } catch (err) {
            console.error('删除搜索历史失败:', err);
        }
    }

    // 隐藏搜索历史
    function hideSearchHistory() {
        const historyContainer = document.getElementById('searchHistory');
        if (historyContainer) {
            historyContainer.style.display = 'none';
        }
    }

    // 初始化搜索历史功能
    function initSearchHistory() {
        const searchInput = document.getElementById('searchInput');
        const searchForm = searchInput ? searchInput.closest('form') : null;
        
        if (!searchInput) return;

        // 保存当前搜索（如果URL中有查询参数）
        if (searchForm) {
            const urlParams = new URLSearchParams(window.location.search);
            const query = urlParams.get('q');
            if (query) {
                saveSearchHistory(query);
            }
        }

        // 点击/聚焦搜索框时显示历史
        searchInput.addEventListener('focus', function() {
            showSearchHistory();
        });
        // 即便已经处于焦点，再次点击也能重新展开历史
        searchInput.addEventListener('click', function() {
            showSearchHistory();
        });

        // 输入时实时更新显示匹配的历史
        searchInput.addEventListener('input', function() {
            showSearchHistory();
        });

        // 提交表单时保存搜索历史
        if (searchForm) {
            searchForm.addEventListener('submit', function(e) {
                const query = searchInput.value.trim();
                if (query) {
                    saveSearchHistory(query);
                }
            });
        }

        // 点击页面其他地方时隐藏历史
        document.addEventListener('click', function(e) {
            const historyContainer = document.getElementById('searchHistory');
            const searchBoxContainer = searchInput ? searchInput.closest('.search-box-container') : null;
            
            if (historyContainer && searchBoxContainer) {
                if (!searchBoxContainer.contains(e.target)) {
                    hideSearchHistory();
                }
            }
        });
    }

    // 页面加载完成后初始化
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initSearchHistory);
    } else {
        initSearchHistory();
    }
})();

