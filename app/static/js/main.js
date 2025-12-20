// 搜索表单增强功能
document.addEventListener('DOMContentLoaded', function() {
    const searchForm = document.querySelector('.search-form');
    const searchInput = document.getElementById('searchInput');
    
    if (searchForm && searchInput) {
        // 自动聚焦搜索框
        searchInput.focus();
        
        // 回车键搜索
        searchInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                searchForm.submit();
            }
        });
        
        // 清空按钮（可选功能）
        // 可以添加一个清空按钮来清除搜索框
    }
});

// 平滑滚动到结果区域（如果有结果）
if (document.querySelector('.results-section')) {
    setTimeout(function() {
        document.querySelector('.results-section').scrollIntoView({ 
            behavior: 'smooth',
            block: 'start'
        });
    }, 100);
}

// 加载分类列表（首页只显示3条）
document.addEventListener('DOMContentLoaded', function() {
    const categoriesList = document.getElementById('categories-list');
    if (categoriesList) {
        fetch('/api/categories')
            .then(response => response.json())
            .then(data => {
                if (data.success && data.categories.length > 0) {
                    let html = '<div style="display: flex; flex-wrap: wrap; gap: 10px; align-items: center;">';
                    
                    // 只显示前3条
                    const displayCount = Math.min(3, data.categories.length);
                    for (let i = 0; i < displayCount; i++) {
                        const category = data.categories[i];
                        html += `<a href="/category/${encodeURIComponent(category.en_name)}" 
                                    style="padding: 8px 15px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                                           color: white; text-decoration: none; border-radius: 20px; 
                                           font-size: 0.9rem;">${category.zh_name}</a>`;
                    }
                    
                    // 如果超过3条，显示省略号和"更多"按钮
                    if (data.categories.length > 3) {
                        html += '<span style="color: #666; margin: 0 5px;">...</span>';
                        html += `<a href="/categories" 
                                    style="padding: 8px 15px; background: linear-gradient(135deg, #764ba2 0%, #667eea 100%); 
                                           color: white; text-decoration: none; border-radius: 20px; 
                                           font-size: 0.9rem; font-weight: bold;">更多</a>`;
                    }
                    
                    html += '</div>';
                    categoriesList.innerHTML = html;
                } else {
                    categoriesList.innerHTML = '<p>暂无分类</p>';
                }
            })
            .catch(error => {
                console.error('加载分类失败:', error);
                categoriesList.innerHTML = '<p>加载分类失败</p>';
            });
    }
});
