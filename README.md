# 团队协作系统

基于 Flask + 原生 JavaScript 的前后端分离团队协作项目管理系统。

## 功能特性

- **用户认证**: 注册、登录、JWT Token 鉴权
- **项目管理**: 创建项目、添加/移除成员、查看项目进展
- **任务管理**: 创建、编辑、删除任务，状态流转（待办→进行中→审核中→已完成）
- **优先级设置**: 低/中/高/紧急四级优先级
- **分页与筛选**: 按状态、优先级、成员、关键词筛选，支持分页
- **操作记录**: 任务的所有变更自动记录审计日志
- **权限控制**: 项目负责人可管理成员，查看团队进展

## 技术栈

- **后端**: Python Flask + SQLAlchemy + Flask-JWT-Extended
- **前端**: HTML5 + CSS3 + Vanilla JavaScript
- **数据库**: SQLite
- **接口风格**: RESTful API

## 快速启动

```bash
# 在项目根目录执行（需要先安装依赖，venv已预装）
python run.py
```

启动后访问 http://localhost:5002 即可使用。

如需单独安装依赖：
```bash
./venv/Scripts/activate   # Windows
pip install -r backend/requirements.txt
```

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/auth/register | 注册 |
| POST | /api/auth/login | 登录 |
| GET | /api/auth/me | 当前用户信息 |
| GET | /api/projects | 项目列表(分页) |
| POST | /api/projects | 创建项目 |
| GET | /api/projects/:id | 项目详情 |
| PUT | /api/projects/:id | 编辑项目 |
| POST | /api/projects/:id/members | 添加成员 |
| DELETE | /api/projects/:id/members/:uid | 移除成员 |
| GET | /api/projects/:id/progress | 项目进展统计 |
| GET | /api/projects/:id/tasks | 任务列表(分页+筛选) |
| POST | /api/projects/:id/tasks | 创建任务 |
| GET | /api/tasks/:id | 任务详情 |
| PUT | /api/tasks/:id | 编辑任务 |
| DELETE | /api/tasks/:id | 删除任务 |
| GET | /api/tasks/my | 我的任务(分页+筛选) |
| GET | /api/tasks/:id/logs | 任务操作记录 |
| GET | /api/users/search?q= | 搜索用户 |
