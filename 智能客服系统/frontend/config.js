// 客服系统配置
const CONFIG = {
    // API服务器地址
    API_URL: 'http://localhost:8000',

    // 知识库API
    KNOWLEDGE_API: 'http://localhost:8000/api/knowledge',
    
    // 默认模型
    DEFAULT_MODEL: 'deepseek-chat',
    
    // 默认参数
    DEFAULT_TEMPERATURE: 0.7,
    DEFAULT_MAX_TOKENS: 500,
    
    // 会话设置
    SESSION_TIMEOUT: 30 * 60 * 1000, // 30分钟
    MAX_SESSIONS: 20,
    
    // 文件上传
    MAX_FILE_SIZE: 10 * 1024 * 1024, // 10MB
    ALLOWED_FILE_TYPES: ['.pdf', '.txt', '.docx', '.md', '.json'],
    
    // 界面设置
    AUTO_SCROLL: true,
    SOUND_NOTIFICATION: true,
    DARK_MODE: false
};

// 导出配置
if (typeof module !== 'undefined' && module.exports) {
    module.exports = CONFIG;
}