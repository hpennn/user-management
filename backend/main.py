"""
用户统一管理后台 - FastAPI 主程序
聚合展示所有子项目的注册用户数据
"""

import os
import sqlite3
import secrets
import json
import httpx
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Depends, Header, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from config import (
    ADMIN_USERNAME, ADMIN_PASSWORD, TOKEN_EXPIRE_SECONDS,
    get_project_list, get_project, PROJECTS
)

# ==================== 内存 Token 存储 ====================
_tokens: Dict[str, dict] = {}


def verify_token(authorization: Optional[str] = Header(None)) -> str:
    """验证Token，返回用户名"""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="未授权")
    token = authorization[7:]
    token_info = _tokens.get(token)
    if not token_info:
        raise HTTPException(status_code=401, detail="Token无效")
    if token_info["expires_at"] < datetime.now():
        del _tokens[token]
        raise HTTPException(status_code=401, detail="Token已过期")
    return token_info["username"]


# ==================== 数据库操作工具 ====================
def get_readonly_db(db_path: str) -> sqlite3.Connection:
    """以只读模式打开SQLite数据库"""
    if not os.path.exists(db_path):
        raise HTTPException(status_code=404, detail=f"数据库文件不存在: {db_path}")
    # 使用 URI 模式只读打开
    uri = f"file:{db_path}?mode=ro"
    try:
        conn = sqlite3.connect(uri, uri=True)
        conn.row_factory = sqlite3.Row
        return conn
    except sqlite3.Error as e:
        raise HTTPException(status_code=500, detail=f"数据库连接失败: {str(e)}")


def query_users_ai_staff(db_path: str, search: str = "", page: int = 1, page_size: int = 50) -> Dict:
    """查询 ai-staff / marketing-craft 类型的用户（自动检测 admin 或 users 表）"""
    conn = get_readonly_db(db_path)
    try:
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]

        if "admin" in tables:
            table = "admin"
            count_sql = "SELECT COUNT(*) FROM admin"
            count_params = []
            if search:
                count_sql += " WHERE phone LIKE ? OR username LIKE ?"
                count_params = [f"%{search}%", f"%{search}%"]
            total = conn.execute(count_sql, count_params).fetchone()[0]

            offset = (page - 1) * page_size
            sql = "SELECT id, username, phone, created_at FROM admin"
            params = []
            if search:
                sql += " WHERE phone LIKE ? OR username LIKE ?"
                params = [f"%{search}%", f"%{search}%"]
            sql += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
            params.extend([page_size, offset])
            rows = conn.execute(sql, params).fetchall()

            users = []
            for row in rows:
                users.append({
                    "id": row["id"],
                    "phone": row["phone"],
                    "nickname": row["username"] or "",
                    "created_at": row["created_at"],
                    "last_login_at": None,
                })
            trend = _get_trend_data(conn, "admin", "created_at", search)
        else:
            table = "users"
            count_sql = "SELECT COUNT(*) FROM users"
            count_params = []
            if search:
                count_sql += " WHERE phone LIKE ? OR nickname LIKE ?"
                count_params = [f"%{search}%", f"%{search}%"]
            total = conn.execute(count_sql, count_params).fetchone()[0]

            offset = (page - 1) * page_size
            sql = "SELECT id, phone, nickname, created_at, last_login_at FROM users"
            params = []
            if search:
                sql += " WHERE phone LIKE ? OR nickname LIKE ?"
                params = [f"%{search}%", f"%{search}%"]
            sql += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
            params.extend([page_size, offset])
            rows = conn.execute(sql, params).fetchall()

            users = []
            for row in rows:
                users.append({
                    "id": row["id"],
                    "phone": row["phone"],
                    "nickname": row["nickname"],
                    "created_at": row["created_at"],
                    "last_login_at": row["last_login_at"],
                })
            trend = _get_trend_data(conn, "users", "created_at", search)

        return {"total": total, "users": users, "trend": trend}
    finally:
        conn.close()


def query_users_deploy_easy(db_path: str, search: str = "", page: int = 1, page_size: int = 50) -> Dict:
    """查询 deploy-easy 认证库用户（users 表: id, phone, nickname, created_at, last_login_at）"""
    conn = get_readonly_db(db_path)
    try:
        # 总数
        count_sql = "SELECT COUNT(*) FROM users"
        count_params = []
        if search:
            count_sql += " WHERE phone LIKE ? OR nickname LIKE ?"
            count_params = [f"%{search}%", f"%{search}%"]
        total = conn.execute(count_sql, count_params).fetchone()[0]

        # 用户列表
        offset = (page - 1) * page_size
        sql = "SELECT id, phone, nickname, created_at, last_login_at FROM users"
        params = []
        if search:
            sql += " WHERE phone LIKE ? OR nickname LIKE ?"
            params = [f"%{search}%", f"%{search}%"]
        sql += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
        params.extend([page_size, offset])
        rows = conn.execute(sql, params).fetchall()

        users = []
        for row in rows:
            users.append({
                "id": row["id"],
                "phone": row["phone"],
                "nickname": row["nickname"] or "",
                "created_at": row["created_at"],
                "last_login_at": row["last_login_at"],
            })

        # 趋势数据
        trend = _get_trend_data(conn, "users", "created_at", search)

        return {"total": total, "users": users, "trend": trend}
    finally:
        conn.close()


def query_users_ai_cs_admin(db_path: str, search: str = "", page: int = 1, page_size: int = 50) -> Dict:
    """查询 ai-cs-manager（只有admin，无注册用户）"""
    try:
        with open(db_path, "r", encoding="utf-8") as f:
            config = json.load(f)
    except (IOError, json.JSONDecodeError):
        config = {}

    admin_user = config.get("admin_username", "admin")
    users = [{
        "id": 1,
        "username": admin_user,
        "role": "admin",
        "created_at": "-",
        "note": "单管理员模式，无注册用户",
    }]
    return {"total": 1 if admin_user else 0, "users": users, "trend": []}


async def query_users_cloudflare_kv(project: Dict, search: str = "", page: int = 1, page_size: int = 50) -> Dict:
    """查询 Cloudflare KV 类型的用户（通过预留API接口）"""
    api_endpoint = project.get("api_endpoint", "")
    api_token = project.get("api_token", "")

    if not api_endpoint:
        return {
            "total": 0,
            "users": [],
            "trend": [],
            "message": "未配置API端点，该项目为预留状态",
        }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                api_endpoint,
                headers={"Authorization": f"Bearer {api_token}"} if api_token else {},
                params={"search": search, "page": page, "page_size": page_size},
            )
            resp.raise_for_status()
            data = resp.json()
            return data
    except Exception as e:
        return {
            "total": 0,
            "users": [],
            "trend": [],
            "message": f"API请求失败: {str(e)}",
        }


def _get_trend_data(conn: sqlite3.Connection, table: str, date_col: str, search: str = "") -> List[Dict]:
    """获取用户注册趋势（最近30天）"""
    try:
        # 检查列是否存在
        cursor = conn.execute(f"PRAGMA table_info({table})")
        columns = [row["name"] for row in cursor.fetchall()]
        if date_col not in columns:
            return []

        # 最近30天每天的注册数
        # SQLite中created_at可能是TEXT格式
        sql = f"""
            SELECT
                DATE({date_col}) as day,
                COUNT(*) as count
            FROM {table}
        """
        params = []
        if search:
            sql += " WHERE "
            if "phone" in columns and "nickname" in columns:
                sql += "phone LIKE ? OR nickname LIKE ?"
                params = [f"%{search}%", f"%{search}%"]
            elif "phone" in columns and "username" in columns:
                sql += "phone LIKE ? OR username LIKE ?"
                params = [f"%{search}%", f"%{search}%"]
            elif "phone" in columns:
                sql += "phone LIKE ?"
                params = [f"%{search}%"]
            elif "username" in columns:
                sql += "username LIKE ?"
                params = [f"%{search}%"]
            elif "user_id" in columns:
                sql += "user_id LIKE ?"
                params = [f"%{search}%"]
            else:
                sql = sql.replace(" WHERE ", "")
                params = []
        sql += f"""
            GROUP BY DATE({date_col})
            ORDER BY day DESC
            LIMIT 30
        """
        rows = conn.execute(sql, params).fetchall()
        result = [{"day": row["day"], "count": row["count"]} for row in rows if row["day"]]
        return list(reversed(result))
    except Exception:
        return []


def get_count_ai_staff(db_path: str) -> int:
    try:
        conn = get_readonly_db(db_path)
        try:
            tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
            if "admin" in tables:
                return conn.execute("SELECT COUNT(*) FROM admin").fetchone()[0]
            return conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        finally:
            conn.close()
    except HTTPException:
        return 0


def get_count_deploy_easy(db_path: str) -> int:
    try:
        conn = get_readonly_db(db_path)
        try:
            return conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        finally:
            conn.close()
    except HTTPException:
        return 0


def get_count_ai_cs_admin(db_path: str) -> int:
    try:
        with open(db_path, "r", encoding="utf-8") as f:
            config = json.load(f)
        return 1 if config.get("admin_username") else 0
    except Exception:
        return 0


# ==================== 数据模型 ====================
class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    token: str
    username: str
    expires_at: str


# ==================== FastAPI 应用 ====================
@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时清理过期token
    yield
    # 关闭时清理
    _tokens.clear()


app = FastAPI(title="用户统一管理后台", lifespan=lifespan)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================== 认证接口 ====================
@app.post("/api/login", response_model=LoginResponse)
async def login(req: LoginRequest):
    """管理员登录"""
    if req.username != ADMIN_USERNAME or req.password != ADMIN_PASSWORD:
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    token = secrets.token_hex(32)
    expires_at = datetime.now() + timedelta(seconds=TOKEN_EXPIRE_SECONDS)
    _tokens[token] = {
        "username": req.username,
        "expires_at": expires_at,
    }

    return LoginResponse(
        token=token,
        username=req.username,
        expires_at=expires_at.isoformat(),
    )


@app.post("/api/logout")
async def logout(authorization: Optional[str] = Header(None)):
    """退出登录"""
    if authorization and authorization.startswith("Bearer "):
        token = authorization[7:]
        if token in _tokens:
            del _tokens[token]
    return {"message": "已退出登录"}


@app.get("/api/me")
async def me(username: str = Depends(verify_token)):
    """获取当前用户信息"""
    return {"username": username}


# ==================== 项目列表接口 ====================
@app.get("/api/projects")
async def list_projects(username: str = Depends(verify_token)):
    """获取项目列表"""
    return {"projects": get_project_list()}


# ==================== 总览接口 ====================
@app.get("/api/overview")
async def get_overview(username: str = Depends(verify_token)):
    """获取各项目用户数量总览"""
    overview = []
    total_users = 0

    for key, project in PROJECTS.items():
        db_type = project["db_type"]
        db_path = project.get("db_path", "")
        user_count = 0

        try:
            if db_type == "ai_staff_users":
                user_count = get_count_ai_staff(db_path)
            elif db_type in ("deploy_easy_users", "deploy_easy_auth"):
                user_count = get_count_deploy_easy(db_path)
            elif db_type == "ai_cs_admin":
                user_count = get_count_ai_cs_admin(db_path)
            elif db_type == "cloudflare_kv":
                user_count = 0  # 预留API，总览不主动请求
        except Exception:
            user_count = 0

        total_users += user_count
        overview.append({
            "key": key,
            "name": project["name"],
            "domain": project.get("domain", ""),
            "db_type": db_type,
            "status": project.get("status", "active"),
            "user_count": user_count,
        })

    return {
        "total_projects": len(PROJECTS),
        "total_users": total_users,
        "projects": overview,
    }


# ==================== 用户列表接口 ====================
@app.get("/api/users/{project_key}")
async def get_project_users(
    project_key: str,
    search: str = Query("", description="搜索关键词"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(50, ge=1, le=200, description="每页数量"),
    username: str = Depends(verify_token),
):
    """获取指定项目的用户列表"""
    project = get_project(project_key)
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    db_type = project["db_type"]

    if db_type == "ai_staff_users":
        result = query_users_ai_staff(project["db_path"], search, page, page_size)
    elif db_type in ("deploy_easy_users", "deploy_easy_auth"):
        result = query_users_deploy_easy(project["db_path"], search, page, page_size)
    elif db_type == "ai_cs_admin":
        result = query_users_ai_cs_admin(project["db_path"], search, page, page_size)
    elif db_type == "cloudflare_kv":
        result = await query_users_cloudflare_kv(project, search, page, page_size)
    else:
        raise HTTPException(status_code=400, detail="不支持的数据库类型")

    result["project"] = {
        "key": project_key,
        "name": project["name"],
        "domain": project.get("domain", ""),
        "db_type": db_type,
        "status": project.get("status", "active"),
    }
    result["page"] = page
    result["page_size"] = page_size

    return result


# ==================== 健康检查 ====================
@app.get("/api/health")
async def health():
    """健康检查"""
    return {"status": "ok", "time": datetime.now().isoformat()}


# ==================== 静态文件（前端） ====================
# 前端页面通过挂载静态目录提供
frontend_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frontend")
if os.path.exists(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8800)

