from datetime import datetime
from functools import wraps
import os
import sys

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from flask_jwt_extended import (
    JWTManager, create_access_token, jwt_required, get_jwt_identity
)
from werkzeug.security import generate_password_hash, check_password_hash

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Config
from models import db, User, Project, Task, OperationLog, project_members

FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'frontend'))

app = Flask(__name__)
app.config.from_object(Config)
CORS(app)
jwt = JWTManager(app)
db.init_app(app)

with app.app_context():
    db.create_all()


@app.route('/')
def serve_index():
    return send_from_directory(FRONTEND_DIR, 'index.html')


@app.route('/css/<path:filename>')
def serve_css(filename):
    return send_from_directory(os.path.join(FRONTEND_DIR, 'css'), filename)


@app.route('/js/<path:filename>')
def serve_js(filename):
    return send_from_directory(os.path.join(FRONTEND_DIR, 'js'), filename)


# --- Helpers ---

def log_operation(task_id, user_id, action, detail=None):
    log = OperationLog(task_id=task_id, user_id=user_id, action=action, detail=detail)
    db.session.add(log)


def paginate_query(query):
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', Config.PAGE_SIZE, type=int)
    per_page = min(per_page, 100)
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    return pagination


def require_project_member(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        project_id = kwargs.get('project_id')
        user_id = int(get_jwt_identity())
        user = User.query.get(user_id)
        project = Project.query.get_or_404(project_id)
        member_ids = [m.id for m in project.members]
        if user_id not in member_ids and project.owner_id != user_id and not user.is_superadmin:
            return jsonify({'error': '您不是该项目的成员'}), 403
        kwargs['project'] = project
        kwargs['current_user_id'] = user_id
        return f(*args, **kwargs)
    return wrapper


def require_admin(f):
    @wraps(f)
    @jwt_required()
    def wrapper(*args, **kwargs):
        user_id = int(get_jwt_identity())
        user = User.query.get(user_id)
        if not user or not user.is_admin:
            return jsonify({'error': '需要管理员权限'}), 403
        kwargs['current_user'] = user
        return f(*args, **kwargs)
    return wrapper


def require_superadmin(f):
    @wraps(f)
    @jwt_required()
    def wrapper(*args, **kwargs):
        user_id = int(get_jwt_identity())
        user = User.query.get(user_id)
        if not user or not user.is_superadmin:
            return jsonify({'error': '需要超级管理员权限'}), 403
        kwargs['current_user'] = user
        return f(*args, **kwargs)
    return wrapper


# --- Auth ---

@app.route('/api/auth/register', methods=['POST'])
def register():
    data = request.get_json()
    if not data or not data.get('username') or not data.get('password') or not data.get('email'):
        return jsonify({'error': '用户名、邮箱和密码不能为空'}), 400

    if User.query.filter_by(username=data['username']).first():
        return jsonify({'error': '用户名已存在'}), 409
    if User.query.filter_by(email=data['email']).first():
        return jsonify({'error': '邮箱已被注册'}), 409

    user = User(
        username=data['username'],
        email=data['email'],
        password_hash=generate_password_hash(data['password']),
        display_name=data.get('display_name', data['username'])
    )
    db.session.add(user)
    db.session.commit()

    token = create_access_token(identity=str(user.id))
    return jsonify({'token': token, 'user': user.to_dict()}), 201


@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    if not data or not data.get('username') or not data.get('password'):
        return jsonify({'error': '用户名和密码不能为空'}), 400

    user = User.query.filter_by(username=data['username']).first()
    if not user or not check_password_hash(user.password_hash, data['password']):
        return jsonify({'error': '用户名或密码错误'}), 401

    token = create_access_token(identity=str(user.id))
    return jsonify({'token': token, 'user': user.to_dict()})


@app.route('/api/auth/me', methods=['GET'])
@jwt_required()
def get_me():
    user = User.query.get(int(get_jwt_identity()))
    return jsonify(user.to_dict())


# --- Projects ---

@app.route('/api/projects', methods=['GET'])
@jwt_required()
def list_projects():
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    if user.is_superadmin:
        query = Project.query
    else:
        query = Project.query.filter(
            db.or_(
                Project.owner_id == user_id,
                Project.members.any(User.id == user_id)
            )
        )
    pagination = paginate_query(query.order_by(Project.created_at.desc()))
    return jsonify({
        'items': [p.to_dict() for p in pagination.items],
        'total': pagination.total,
        'page': pagination.page,
        'pages': pagination.pages
    })


@app.route('/api/projects', methods=['POST'])
@jwt_required()
def create_project():
    data = request.get_json()
    user_id = int(get_jwt_identity())
    if not data or not data.get('name'):
        return jsonify({'error': '项目名称不能为空'}), 400

    project = Project(name=data['name'], description=data.get('description', ''), owner_id=user_id)
    db.session.add(project)
    db.session.flush()
    stmt = project_members.insert().values(user_id=user_id, project_id=project.id, role='owner')
    db.session.execute(stmt)
    db.session.commit()
    return jsonify(project.to_dict(include_members=True)), 201


@app.route('/api/projects/<int:project_id>', methods=['GET'])
@jwt_required()
@require_project_member
def get_project(project_id, project, current_user_id):
    return jsonify(project.to_dict(include_members=True))


@app.route('/api/projects/<int:project_id>', methods=['PUT'])
@jwt_required()
@require_project_member
def update_project(project_id, project, current_user_id):
    if project.owner_id != current_user_id:
        return jsonify({'error': '只有项目负责人可以编辑项目'}), 403
    data = request.get_json()
    if data.get('name'):
        project.name = data['name']
    if 'description' in data:
        project.description = data['description']
    db.session.commit()
    return jsonify(project.to_dict(include_members=True))


@app.route('/api/projects/<int:project_id>/members', methods=['POST'])
@jwt_required()
@require_project_member
def add_member(project_id, project, current_user_id):
    if project.owner_id != current_user_id:
        return jsonify({'error': '只有项目负责人可以添加成员'}), 403
    data = request.get_json()
    username = data.get('username')
    if not username:
        return jsonify({'error': '请提供用户名'}), 400
    user = User.query.filter_by(username=username).first()
    if not user:
        return jsonify({'error': '用户不存在'}), 404
    if user in project.members:
        return jsonify({'error': '该用户已是项目成员'}), 409

    stmt = project_members.insert().values(
        user_id=user.id, project_id=project.id, role=data.get('role', 'member')
    )
    db.session.execute(stmt)
    db.session.commit()
    return jsonify({'message': '成员添加成功', 'user': user.to_dict()}), 201


@app.route('/api/projects/<int:project_id>/members/<int:user_id>', methods=['DELETE'])
@jwt_required()
@require_project_member
def remove_member(project_id, user_id, project, current_user_id):
    if project.owner_id != current_user_id:
        return jsonify({'error': '只有项目负责人可以移除成员'}), 403
    if user_id == project.owner_id:
        return jsonify({'error': '不能移除项目负责人'}), 400

    stmt = project_members.delete().where(
        project_members.c.user_id == user_id,
        project_members.c.project_id == project_id
    )
    db.session.execute(stmt)
    db.session.commit()
    return jsonify({'message': '成员已移除'})


@app.route('/api/projects/<int:project_id>/progress', methods=['GET'])
@jwt_required()
@require_project_member
def project_progress(project_id, project, current_user_id):
    tasks = project.tasks.all()
    total = len(tasks)
    status_counts = {}
    for s in Task.STATUS_OPTIONS:
        status_counts[s] = sum(1 for t in tasks if t.status == s)
    member_progress = []
    for member in project.members:
        member_tasks = [t for t in tasks if t.assignee_id == member.id]
        member_progress.append({
            'user': member.to_dict(),
            'total': len(member_tasks),
            'done': sum(1 for t in member_tasks if t.status == 'done'),
            'in_progress': sum(1 for t in member_tasks if t.status == 'in_progress')
        })
    return jsonify({
        'total_tasks': total,
        'status_counts': status_counts,
        'member_progress': member_progress
    })


# --- Tasks ---

@app.route('/api/projects/<int:project_id>/tasks', methods=['GET'])
@jwt_required()
@require_project_member
def list_tasks(project_id, project, current_user_id):
    query = Task.query.filter_by(project_id=project_id)

    status = request.args.get('status')
    if status:
        query = query.filter_by(status=status)
    priority = request.args.get('priority')
    if priority:
        query = query.filter_by(priority=priority)
    assignee_id = request.args.get('assignee_id', type=int)
    if assignee_id:
        query = query.filter_by(assignee_id=assignee_id)
    keyword = request.args.get('keyword')
    if keyword:
        query = query.filter(Task.title.contains(keyword))

    sort = request.args.get('sort', 'created_at')
    order = request.args.get('order', 'desc')
    sort_col = getattr(Task, sort, Task.created_at)
    query = query.order_by(sort_col.desc() if order == 'desc' else sort_col.asc())

    pagination = paginate_query(query)
    return jsonify({
        'items': [t.to_dict() for t in pagination.items],
        'total': pagination.total,
        'page': pagination.page,
        'pages': pagination.pages
    })


@app.route('/api/tasks/my', methods=['GET'])
@jwt_required()
def my_tasks():
    user_id = int(get_jwt_identity())
    query = Task.query.filter_by(assignee_id=user_id)

    status = request.args.get('status')
    if status:
        query = query.filter_by(status=status)
    priority = request.args.get('priority')
    if priority:
        query = query.filter_by(priority=priority)

    pagination = paginate_query(query.order_by(Task.updated_at.desc()))
    return jsonify({
        'items': [t.to_dict() for t in pagination.items],
        'total': pagination.total,
        'page': pagination.page,
        'pages': pagination.pages
    })


@app.route('/api/projects/<int:project_id>/tasks', methods=['POST'])
@jwt_required()
@require_project_member
def create_task(project_id, project, current_user_id):
    data = request.get_json()
    if not data or not data.get('title'):
        return jsonify({'error': '任务标题不能为空'}), 400

    due_date = None
    if data.get('due_date'):
        try:
            due_date = datetime.fromisoformat(data['due_date'])
        except ValueError:
            return jsonify({'error': '日期格式错误'}), 400

    task = Task(
        title=data['title'],
        description=data.get('description', ''),
        status=data.get('status', 'todo'),
        priority=data.get('priority', 'medium'),
        project_id=project_id,
        creator_id=current_user_id,
        assignee_id=data.get('assignee_id'),
        due_date=due_date
    )
    db.session.add(task)
    db.session.flush()
    log_operation(task.id, current_user_id, 'create', f'创建任务: {task.title}')
    db.session.commit()
    return jsonify(task.to_dict()), 201


@app.route('/api/tasks/<int:task_id>', methods=['GET'])
@jwt_required()
def get_task(task_id):
    task = Task.query.get_or_404(task_id)
    return jsonify(task.to_dict())


@app.route('/api/tasks/<int:task_id>', methods=['PUT'])
@jwt_required()
def update_task(task_id):
    user_id = int(get_jwt_identity())
    task = Task.query.get_or_404(task_id)
    data = request.get_json()
    changes = []

    if 'title' in data and data['title'] != task.title:
        changes.append(f'标题: {task.title} -> {data["title"]}')
        task.title = data['title']
    if 'description' in data:
        task.description = data['description']
        changes.append('更新了描述')
    if 'status' in data and data['status'] != task.status:
        if data['status'] not in Task.STATUS_OPTIONS:
            return jsonify({'error': f'无效状态，可选: {Task.STATUS_OPTIONS}'}), 400
        changes.append(f'状态: {task.status} -> {data["status"]}')
        task.status = data['status']
    if 'priority' in data and data['priority'] != task.priority:
        if data['priority'] not in Task.PRIORITY_OPTIONS:
            return jsonify({'error': f'无效优先级，可选: {Task.PRIORITY_OPTIONS}'}), 400
        changes.append(f'优先级: {task.priority} -> {data["priority"]}')
        task.priority = data['priority']
    if 'assignee_id' in data and data['assignee_id'] != task.assignee_id:
        new_assignee = User.query.get(data['assignee_id']) if data['assignee_id'] else None
        old_name = (task.assignee.display_name if task.assignee else '无')
        new_name = (new_assignee.display_name if new_assignee else '无')
        changes.append(f'指派: {old_name} -> {new_name}')
        task.assignee_id = data['assignee_id']
    if 'due_date' in data:
        if data['due_date']:
            try:
                task.due_date = datetime.fromisoformat(data['due_date'])
            except ValueError:
                return jsonify({'error': '日期格式错误'}), 400
        else:
            task.due_date = None
        changes.append('更新了截止日期')

    task.updated_at = datetime.utcnow()
    if changes:
        log_operation(task.id, user_id, 'update', '; '.join(changes))
    db.session.commit()
    return jsonify(task.to_dict())


@app.route('/api/tasks/<int:task_id>', methods=['DELETE'])
@jwt_required()
def delete_task(task_id):
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    task = Task.query.get_or_404(task_id)
    project = Project.query.get(task.project_id)
    if task.creator_id != user_id and project.owner_id != user_id and not user.is_admin:
        return jsonify({'error': '只有任务创建者、项目负责人或管理员可以删除任务'}), 403
    db.session.delete(task)
    db.session.commit()
    return jsonify({'message': '任务已删除'})


@app.route('/api/tasks/<int:task_id>/logs', methods=['GET'])
@jwt_required()
def task_logs(task_id):
    Task.query.get_or_404(task_id)
    query = OperationLog.query.filter_by(task_id=task_id).order_by(OperationLog.created_at.desc())
    pagination = paginate_query(query)
    return jsonify({
        'items': [l.to_dict() for l in pagination.items],
        'total': pagination.total,
        'page': pagination.page,
        'pages': pagination.pages
    })


# --- Users search (for adding members) ---

@app.route('/api/users/search', methods=['GET'])
@jwt_required()
def search_users():
    q = request.args.get('q', '')
    if len(q) < 1:
        return jsonify([])
    users = User.query.filter(
        db.or_(User.username.contains(q), User.display_name.contains(q))
    ).limit(10).all()
    return jsonify([u.to_dict() for u in users])


# --- Admin: User Management ---

@app.route('/api/admin/users', methods=['GET'])
@require_admin
def admin_list_users(current_user):
    query = User.query
    role = request.args.get('role')
    if role:
        query = query.filter_by(role=role)
    keyword = request.args.get('keyword')
    if keyword:
        query = query.filter(db.or_(User.username.contains(keyword), User.display_name.contains(keyword)))
    pagination = paginate_query(query.order_by(User.created_at.desc()))
    return jsonify({
        'items': [u.to_dict() for u in pagination.items],
        'total': pagination.total,
        'page': pagination.page,
        'pages': pagination.pages
    })


@app.route('/api/admin/users', methods=['POST'])
@require_superadmin
def admin_create_user(current_user):
    data = request.get_json()
    if not data or not data.get('username') or not data.get('password') or not data.get('email'):
        return jsonify({'error': '用户名、邮箱和密码不能为空'}), 400
    if User.query.filter_by(username=data['username']).first():
        return jsonify({'error': '用户名已存在'}), 409
    if User.query.filter_by(email=data['email']).first():
        return jsonify({'error': '邮箱已被注册'}), 409

    role = data.get('role', 'member')
    if role not in ('superadmin', 'admin', 'member'):
        return jsonify({'error': '无效角色'}), 400

    user = User(
        username=data['username'],
        email=data['email'],
        password_hash=generate_password_hash(data['password']),
        display_name=data.get('display_name', data['username']),
        role=role
    )
    db.session.add(user)
    db.session.commit()
    return jsonify(user.to_dict()), 201


@app.route('/api/admin/users/<int:user_id>/role', methods=['PUT'])
@require_superadmin
def admin_set_role(user_id, current_user):
    target = User.query.get_or_404(user_id)
    data = request.get_json()
    new_role = data.get('role')
    if new_role not in ('superadmin', 'admin', 'member'):
        return jsonify({'error': '无效角色，可选: superadmin, admin, member'}), 400
    if target.id == current_user.id:
        return jsonify({'error': '不能修改自己的角色'}), 400
    target.role = new_role
    db.session.commit()
    return jsonify(target.to_dict())


@app.route('/api/admin/users/<int:user_id>', methods=['DELETE'])
@require_superadmin
def admin_delete_user(user_id, current_user):
    target = User.query.get_or_404(user_id)
    if target.id == current_user.id:
        return jsonify({'error': '不能删除自己'}), 400
    db.session.delete(target)
    db.session.commit()
    return jsonify({'message': '用户已删除'})


@app.route('/api/admin/stats', methods=['GET'])
@require_admin
def admin_stats(current_user):
    return jsonify({
        'total_users': User.query.count(),
        'total_projects': Project.query.count(),
        'total_tasks': Task.query.count(),
        'user_by_role': {
            'superadmin': User.query.filter_by(role='superadmin').count(),
            'admin': User.query.filter_by(role='admin').count(),
            'member': User.query.filter_by(role='member').count()
        },
        'task_by_status': {
            s: Task.query.filter_by(status=s).count() for s in Task.STATUS_OPTIONS
        }
    })


if __name__ == '__main__':
    app.run(debug=True, port=5002)
