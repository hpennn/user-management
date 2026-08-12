# user-management

用户统一管理后台 - 聚合展示所有子项目的注册用户数据。

## 功能特性

- 🔐 管理员登录认证（Token机制）
- 📊 总览统计：各项目用户数量一览
- 📋 项目详情：每个项目可展开查看用户列表
- 🔍 搜索筛选：支持按手机号/昵称/用户名搜索
- 📈 注册趋势图：基于 created_at 字段展示最近30天注册趋势
- 🌙 暗色主题：与其他项目统一的设计风格
- 🔒 只读模式：所有数据库连接以只读模式打开，避免误操作

## 支持的项目

| 项目 | 类型 | 数据库 | 状态 |
|------|------|--------|------|
| ai-staff | 手机号+验证码登录 | SQLite (users表) | ✅ 在线 |
| marketing-craft | 手机号+验证码登录 | SQLite (users表) | ✅ 在线 |
| deploy-easy | 用户名+密码注册 | SQLite (users + user_credentials) | ✅ 在线 |
| ai-cs-manager | 单管理员模式 | config.json | ✅ 在线 |
| ai-naming | account+password | Cloudflare KV (预留API) | ⏳ 预留 |
| ai-blessing | account+password | Cloudflare KV (预留API) | ⏳ 预留 |
| ai-copywriter | account+password | Cloudflare KV (预留API) | ⏳ 预留 |
| doc-summary | account+password | Cloudflare KV (预留API) | ⏳ 预留 |
| ai-resume | account+password | Cloudflare KV (预留API) | ⏳ 预留 |

## 技术栈

- **后端**: FastAPI + Python 3.11
- **前端**: Tailwind CSS + Alpine.js + Chart.js (单文件HTML)
- **部署**: Docker + docker-compose

## 快速开始

### Docker 部署

```bash
# 克隆仓库
git clone https://github.com/hpennn/user-management.git
cd user-management

# 启动服务
docker-compose up -d
```

访问 http://localhost:8800

默认账号: `admin` / `admin123456`

### 本地开发

```bash
cd backend
pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt
python main.py
```

## 配置说明

### 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| ADMIN_USERNAME | 管理员用户名 | admin |
| ADMIN_PASSWORD | 管理员密码 | admin123456 |
| AI_STAFF_DB_PATH | ai-staff 数据库路径 | /data/ai-staff/data/ai_staff.db |
| MARKETING_CRAFT_DB_PATH | marketing-craft 数据库路径 | /data/marketing-craft/data/ai_staff.db |
| DEPLOY_EASY_DB_PATH | deploy-easy 数据库路径 | /data/deploy-easy/web/data/deploy.db |
| AI_CS_MANAGER_DB_PATH | ai-cs-manager 配置文件路径 | /data/ai-cs-manager/data/config.json |
| AI_NAMING_API | ai-naming 用户API地址 | https://naming.hpennn.xyz/api/admin/users |
| AI_NAMING_API_TOKEN | ai-naming API Token | - |
| ... | 其他私有项目同理 | - |

### 私有项目 (Cloudflare KV)

对于使用 Cloudflare KV 存储用户数据的私有项目，需要：
1. 在对应项目中部署 `/api/admin/users` 管理员接口
2. 配置 API Token 进行鉴权
3. 配置环境变量 `*_API` 和 `*_API_TOKEN`

API 返回格式要求：
```json
{
  "total": 100,
  "users": [
    { "account": "user1", "nickname": "用户1", "createdAt": 1234567890, ... }
  ],
  "trend": [
    { "day": "2024-01-01", "count": 5 }
  ]
}
```

## API 接口

### 认证
- `POST /api/login` - 登录
- `POST /api/logout` - 退出
- `GET /api/me` - 当前用户信息

### 数据
- `GET /api/projects` - 项目列表
- `GET /api/overview` - 总览统计
- `GET /api/users/{project}` - 指定项目用户列表
  - 参数: `search`, `page`, `page_size`

### 健康检查
- `GET /api/health` - 健康状态

## 目录结构

```
user-management/
├── backend/
│   ├── main.py          # FastAPI 主程序
│   ├── config.py        # 配置管理
│   └── requirements.txt # Python依赖
├── frontend/
│   └── index.html       # 单文件前端
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## License

MIT
