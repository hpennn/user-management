"""
配置管理模块
"""

import os
from typing import Dict, List, Optional

# ==================== 管理员账号 ====================
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123456")

# Token 过期时间（秒）
TOKEN_EXPIRE_SECONDS = 24 * 60 * 60  # 24小时

# ==================== 项目配置 ====================
# 每个项目的数据库路径和用户表类型
# 用户表类型:
#   - "ai_staff_users": ai-staff / marketing-craft 模式，users表含phone字段
#   - "deploy_easy_users": deploy-easy 模式，users + user_credentials表
#   - "ai_cs_admin": ai-cs-manager 模式，无注册用户，只有admin配置
#   - "cloudflare_kv": 私有项目(CF Pages + KV)模式，预留API接口

PROJECTS: Dict[str, Dict] = {
    "ai-staff": {
        "name": "AI智能客服",
        "domain": "www.zhinenti.cn",
        "description": "轻量级对话式AI客服系统",
        "db_type": "ai_staff_users",
        "db_path": os.environ.get(
            "AI_STAFF_DB_PATH",
            "/data/ai-staff/data/ai_staff.db"
        ),
        "user_table": "users",
        "status": "active",
    },
    "marketing-craft": {
        "name": "营销文案生成器",
        "domain": "marketing.hpennn.xyz",
        "description": "AI智能营销内容生成器",
        "db_type": "ai_staff_users",
        "db_path": os.environ.get(
            "MARKETING_CRAFT_DB_PATH",
            "/data/marketing-craft/data/ai_staff.db"
        ),
        "user_table": "users",
        "status": "active",
    },
    "deploy-easy": {
        "name": "一键部署助手",
        "domain": "auto.zhinenti.cn",
        "description": "AI自动化部署助手",
        "db_type": "deploy_easy_users",
        "db_path": os.environ.get(
            "DEPLOY_EASY_DB_PATH",
            "/data/deploy-easy/web/data/deploy.db"
        ),
        "user_table": "users",
        "cred_table": "user_credentials",
        "status": "active",
    },
    "ai-cs-manager": {
        "name": "AI客服管理系统",
        "domain": "cs.zhinenti.cn",
        "description": "多平台电商客服+知识库+网页Widget",
        "db_type": "ai_cs_admin",
        "db_path": os.environ.get(
            "AI_CS_MANAGER_DB_PATH",
            "/data/ai-cs-manager/data/config.json"
        ),
        "status": "active",
    },
    # ============ 私有项目 (Cloudflare KV) ============
    "ai-naming": {
        "name": "AI起名助手",
        "domain": "naming.hpennn.xyz",
        "description": "AI智能起名工具",
        "db_type": "cloudflare_kv",
        "api_endpoint": os.environ.get(
            "AI_NAMING_API",
            "https://naming.hpennn.xyz/api/admin/users"
        ),
        "api_token": os.environ.get("AI_NAMING_API_TOKEN", ""),
        "status": "reserved",
    },
    "ai-blessing": {
        "name": "AI祝福语生成",
        "domain": "blessing.hpennn.xyz",
        "description": "AI智能祝福语生成工具",
        "db_type": "cloudflare_kv",
        "api_endpoint": os.environ.get(
            "AI_BLESSING_API",
            "https://blessing.hpennn.xyz/api/admin/users"
        ),
        "api_token": os.environ.get("AI_BLESSING_API_TOKEN", ""),
        "status": "reserved",
    },
    "ai-copywriter": {
        "name": "AI文案生成",
        "domain": "copywriter.hpennn.xyz",
        "description": "AI智能文案生成工具",
        "db_type": "cloudflare_kv",
        "api_endpoint": os.environ.get(
            "AI_COPYWRITER_API",
            "https://copywriter.hpennn.xyz/api/admin/users"
        ),
        "api_token": os.environ.get("AI_COPYWRITER_API_TOKEN", ""),
        "status": "reserved",
    },
    "doc-summary": {
        "name": "文档摘要工具",
        "domain": "summary.hpennn.xyz",
        "description": "AI文档摘要与总结工具",
        "db_type": "cloudflare_kv",
        "api_endpoint": os.environ.get(
            "DOC_SUMMARY_API",
            "https://summary.hpennn.xyz/api/admin/users"
        ),
        "api_token": os.environ.get("DOC_SUMMARY_API_TOKEN", ""),
        "status": "reserved",
    },
    "ai-resume": {
        "name": "AI简历生成",
        "domain": "resume.hpennn.xyz",
        "description": "AI智能简历生成工具",
        "db_type": "cloudflare_kv",
        "api_endpoint": os.environ.get(
            "AI_RESUME_API",
            "https://resume.hpennn.xyz/api/admin/users"
        ),
        "api_token": os.environ.get("AI_RESUME_API_TOKEN", ""),
        "status": "reserved",
    },
}


def get_project_list() -> List[Dict]:
    """获取项目列表"""
    result = []
    for key, proj in PROJECTS.items():
        result.append({
            "key": key,
            "name": proj["name"],
            "domain": proj.get("domain", ""),
            "description": proj.get("description", ""),
            "db_type": proj["db_type"],
            "status": proj.get("status", "active"),
        })
    return result


def get_project(project_key: str) -> Optional[Dict]:
    """获取单个项目配置"""
    return PROJECTS.get(project_key)
