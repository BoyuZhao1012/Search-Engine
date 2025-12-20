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

