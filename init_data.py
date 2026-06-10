"""
数据初始化脚本 - 创建测试账号和示例数据
运行方式: python init_data.py

账号体系（三级结构）:
  超级管理员: admin / admin123
  项目管理员: pm_zhang / 123456, pm_wang / 123456
  普通成员:   dev_li / 123456, dev_zhao / 123456, dev_chen / 123456,
              dev_liu / 123456, dev_sun / 123456, test_wu / 123456, test_zhou / 123456
"""
import sys
import os
from datetime import datetime, timedelta

backend_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'backend')
sys.path.insert(0, backend_dir)
os.chdir(backend_dir)

from werkzeug.security import generate_password_hash
from app import app
from models import db, User, Project, Task, OperationLog, project_members


def create_users():
    users_data = [
        # 超级管理员
        {'username': 'admin', 'email': 'admin@company.com', 'password': 'admin123',
         'display_name': '系统管理员', 'role': 'superadmin'},
        # 项目管理员
        {'username': 'pm_zhang', 'email': 'zhang@company.com', 'password': '123456',
         'display_name': '张经理', 'role': 'admin'},
        {'username': 'pm_wang', 'email': 'wang@company.com', 'password': '123456',
         'display_name': '王经理', 'role': 'admin'},
        # 普通成员 - 开发
        {'username': 'dev_li', 'email': 'li@company.com', 'password': '123456',
         'display_name': '李明', 'role': 'member'},
        {'username': 'dev_zhao', 'email': 'zhao@company.com', 'password': '123456',
         'display_name': '赵强', 'role': 'member'},
        {'username': 'dev_chen', 'email': 'chen@company.com', 'password': '123456',
         'display_name': '陈飞', 'role': 'member'},
        {'username': 'dev_liu', 'email': 'liu@company.com', 'password': '123456',
         'display_name': '刘洋', 'role': 'member'},
        {'username': 'dev_sun', 'email': 'sun@company.com', 'password': '123456',
         'display_name': '孙伟', 'role': 'member'},
        # 普通成员 - 测试
        {'username': 'test_wu', 'email': 'wu@company.com', 'password': '123456',
         'display_name': '吴芳', 'role': 'member'},
        {'username': 'test_zhou', 'email': 'zhou@company.com', 'password': '123456',
         'display_name': '周敏', 'role': 'member'},
    ]

    users = []
    for data in users_data:
        user = User(
            username=data['username'],
            email=data['email'],
            password_hash=generate_password_hash(data['password']),
            display_name=data['display_name'],
            role=data['role']
        )
        db.session.add(user)
        users.append(user)

    db.session.flush()
    print(f'  创建了 {len(users)} 个用户账号')
    return users


def create_projects_and_tasks(users):
    admin, pm_zhang, pm_wang, dev_li, dev_zhao, dev_chen, dev_liu, dev_sun, test_wu, test_zhou = users

    # --- 项目1: 电商平台重构 (张经理负责) ---
    p1 = Project(name='电商平台重构', description='对现有电商系统进行技术栈升级和架构优化，提升系统性能和用户体验', owner_id=pm_zhang.id)
    db.session.add(p1)
    db.session.flush()

    p1_members = [pm_zhang, dev_li, dev_zhao, dev_chen, test_wu]
    for i, m in enumerate(p1_members):
        role = 'owner' if m == pm_zhang else 'member'
        stmt = project_members.insert().values(user_id=m.id, project_id=p1.id, role=role)
        db.session.execute(stmt)

    p1_tasks = [
        {'title': '用户登录模块重构', 'desc': '将旧的session认证替换为JWT方案', 'status': 'done', 'priority': 'high', 'assignee': dev_li, 'days_ago': 14},
        {'title': '商品列表接口优化', 'desc': '增加Redis缓存层，优化分页查询性能', 'status': 'done', 'priority': 'high', 'assignee': dev_zhao, 'days_ago': 12},
        {'title': '购物车功能迁移', 'desc': '从Cookie方案迁移到后端存储', 'status': 'in_progress', 'priority': 'medium', 'assignee': dev_li, 'days_ago': 7},
        {'title': '支付模块集成测试', 'desc': '编写支付流程的自动化集成测试', 'status': 'in_progress', 'priority': 'urgent', 'assignee': test_wu, 'days_ago': 5},
        {'title': '订单状态机重构', 'desc': '使用状态模式重新设计订单状态流转', 'status': 'review', 'priority': 'high', 'assignee': dev_chen, 'days_ago': 4},
        {'title': '商品搜索引擎接入', 'desc': '集成Elasticsearch替换数据库LIKE查询', 'status': 'todo', 'priority': 'medium', 'assignee': dev_zhao, 'days_ago': 3},
        {'title': '后台管理界面改版', 'desc': '使用Vue3重写后台管理前端', 'status': 'todo', 'priority': 'low', 'assignee': dev_chen, 'days_ago': 2},
        {'title': '数据库索引优化', 'desc': '分析慢查询日志，添加必要索引', 'status': 'todo', 'priority': 'high', 'assignee': dev_li, 'days_ago': 1},
        {'title': '接口文档更新', 'desc': '使用Swagger生成API文档并部署', 'status': 'todo', 'priority': 'low', 'assignee': None, 'days_ago': 1},
        {'title': '性能压测', 'desc': '使用JMeter对核心接口进行压力测试', 'status': 'todo', 'priority': 'medium', 'assignee': test_wu, 'days_ago': 0},
    ]

    for t_data in p1_tasks:
        task = Task(
            title=t_data['title'], description=t_data['desc'],
            status=t_data['status'], priority=t_data['priority'],
            project_id=p1.id, creator_id=pm_zhang.id,
            assignee_id=t_data['assignee'].id if t_data['assignee'] else None,
            due_date=datetime.utcnow() + timedelta(days=7),
            created_at=datetime.utcnow() - timedelta(days=t_data['days_ago']),
            updated_at=datetime.utcnow() - timedelta(days=max(0, t_data['days_ago'] - 1))
        )
        db.session.add(task)
        db.session.flush()
        log = OperationLog(task_id=task.id, user_id=pm_zhang.id, action='create',
                           detail=f'创建任务: {task.title}',
                           created_at=task.created_at)
        db.session.add(log)
        if t_data['status'] != 'todo':
            log2 = OperationLog(task_id=task.id, user_id=(t_data['assignee'] or pm_zhang).id,
                                action='update', detail=f'状态: todo -> {t_data["status"]}',
                                created_at=task.updated_at)
            db.session.add(log2)

    # --- 项目2: 移动App开发 (王经理负责) ---
    p2 = Project(name='移动App开发', description='开发公司移动端应用，支持iOS和Android双平台', owner_id=pm_wang.id)
    db.session.add(p2)
    db.session.flush()

    p2_members = [pm_wang, dev_liu, dev_sun, dev_chen, test_zhou]
    for m in p2_members:
        role = 'owner' if m == pm_wang else 'member'
        stmt = project_members.insert().values(user_id=m.id, project_id=p2.id, role=role)
        db.session.execute(stmt)

    p2_tasks = [
        {'title': 'App框架搭建', 'desc': '使用Flutter搭建项目基础框架', 'status': 'done', 'priority': 'urgent', 'assignee': dev_liu, 'days_ago': 20},
        {'title': '用户注册登录页', 'desc': '实现手机号+验证码登录', 'status': 'done', 'priority': 'high', 'assignee': dev_liu, 'days_ago': 15},
        {'title': '首页信息流开发', 'desc': '实现下拉刷新、上拉加载的信息流', 'status': 'done', 'priority': 'medium', 'assignee': dev_sun, 'days_ago': 10},
        {'title': '消息推送集成', 'desc': '接入极光推送SDK', 'status': 'in_progress', 'priority': 'high', 'assignee': dev_sun, 'days_ago': 5},
        {'title': '个人中心页面', 'desc': '用户信息展示、设置、账号安全', 'status': 'in_progress', 'priority': 'medium', 'assignee': dev_liu, 'days_ago': 4},
        {'title': '图片上传组件', 'desc': '支持拍照、相册选取、裁剪、压缩', 'status': 'review', 'priority': 'medium', 'assignee': dev_chen, 'days_ago': 3},
        {'title': 'UI适配测试', 'desc': '不同屏幕尺寸和系统版本兼容性测试', 'status': 'todo', 'priority': 'high', 'assignee': test_zhou, 'days_ago': 2},
        {'title': '离线缓存方案', 'desc': '实现关键数据的本地缓存和同步', 'status': 'todo', 'priority': 'medium', 'assignee': dev_sun, 'days_ago': 1},
        {'title': 'App性能优化', 'desc': '启动速度、内存占用、帧率优化', 'status': 'todo', 'priority': 'high', 'assignee': dev_liu, 'days_ago': 0},
    ]

    for t_data in p2_tasks:
        task = Task(
            title=t_data['title'], description=t_data['desc'],
            status=t_data['status'], priority=t_data['priority'],
            project_id=p2.id, creator_id=pm_wang.id,
            assignee_id=t_data['assignee'].id if t_data['assignee'] else None,
            due_date=datetime.utcnow() + timedelta(days=14),
            created_at=datetime.utcnow() - timedelta(days=t_data['days_ago']),
            updated_at=datetime.utcnow() - timedelta(days=max(0, t_data['days_ago'] - 1))
        )
        db.session.add(task)
        db.session.flush()
        log = OperationLog(task_id=task.id, user_id=pm_wang.id, action='create',
                           detail=f'创建任务: {task.title}', created_at=task.created_at)
        db.session.add(log)
        if t_data['status'] != 'todo':
            log2 = OperationLog(task_id=task.id, user_id=(t_data['assignee'] or pm_wang).id,
                                action='update', detail=f'状态: todo -> {t_data["status"]}',
                                created_at=task.updated_at)
            db.session.add(log2)

    # --- 项目3: 数据中台建设 (张经理负责) ---
    p3 = Project(name='数据中台建设', description='搭建公司统一数据平台，实现数据采集、存储、分析和可视化', owner_id=pm_zhang.id)
    db.session.add(p3)
    db.session.flush()

    p3_members = [pm_zhang, dev_zhao, dev_sun, test_wu]
    for m in p3_members:
        role = 'owner' if m == pm_zhang else 'member'
        stmt = project_members.insert().values(user_id=m.id, project_id=p3.id, role=role)
        db.session.execute(stmt)

    p3_tasks = [
        {'title': 'ETL管道搭建', 'desc': '使用Airflow搭建数据抽取管道', 'status': 'in_progress', 'priority': 'urgent', 'assignee': dev_zhao, 'days_ago': 8},
        {'title': '数据仓库表设计', 'desc': '设计星型模型的DW层表结构', 'status': 'done', 'priority': 'high', 'assignee': dev_zhao, 'days_ago': 15},
        {'title': '实时数据流接入', 'desc': '使用Kafka接入实时业务数据', 'status': 'todo', 'priority': 'high', 'assignee': dev_sun, 'days_ago': 3},
        {'title': '数据质量监控', 'desc': '建立数据质量检测规则和告警', 'status': 'todo', 'priority': 'medium', 'assignee': test_wu, 'days_ago': 2},
        {'title': '可视化看板开发', 'desc': '用ECharts开发业务数据大屏', 'status': 'todo', 'priority': 'low', 'assignee': dev_sun, 'days_ago': 1},
    ]

    for t_data in p3_tasks:
        task = Task(
            title=t_data['title'], description=t_data['desc'],
            status=t_data['status'], priority=t_data['priority'],
            project_id=p3.id, creator_id=pm_zhang.id,
            assignee_id=t_data['assignee'].id if t_data['assignee'] else None,
            due_date=datetime.utcnow() + timedelta(days=21),
            created_at=datetime.utcnow() - timedelta(days=t_data['days_ago']),
            updated_at=datetime.utcnow() - timedelta(days=max(0, t_data['days_ago'] - 1))
        )
        db.session.add(task)
        db.session.flush()
        log = OperationLog(task_id=task.id, user_id=pm_zhang.id, action='create',
                           detail=f'创建任务: {task.title}', created_at=task.created_at)
        db.session.add(log)
        if t_data['status'] != 'todo':
            log2 = OperationLog(task_id=task.id, user_id=(t_data['assignee'] or pm_zhang).id,
                                action='update', detail=f'状态: todo -> {t_data["status"]}',
                                created_at=task.updated_at)
            db.session.add(log2)

    print(f'  创建了 3 个项目，共 24 个任务')


def init():
    with app.app_context():
        db.drop_all()
        db.create_all()
        print('初始化数据库...')
        users = create_users()
        create_projects_and_tasks(users)
        db.session.commit()
        print('')
        print('=' * 50)
        print('  数据初始化完成！')
        print('=' * 50)
        print('')
        print('  账号信息:')
        print('  ┌────────────┬────────────┬──────────────┐')
        print('  │ 角色       │ 用户名     │ 密码         │')
        print('  ├────────────┼────────────┼──────────────┤')
        print('  │ 超级管理员 │ admin      │ admin123     │')
        print('  │ 项目管理员 │ pm_zhang   │ 123456       │')
        print('  │ 项目管理员 │ pm_wang    │ 123456       │')
        print('  │ 普通成员   │ dev_li     │ 123456       │')
        print('  │ 普通成员   │ dev_zhao   │ 123456       │')
        print('  │ 普通成员   │ dev_chen   │ 123456       │')
        print('  │ 普通成员   │ dev_liu    │ 123456       │')
        print('  │ 普通成员   │ dev_sun    │ 123456       │')
        print('  │ 普通成员   │ test_wu    │ 123456       │')
        print('  │ 普通成员   │ test_zhou  │ 123456       │')
        print('  └────────────┴────────────┴──────────────┘')
        print('')
        print('  现在可以运行 python run.py 启动系统')


if __name__ == '__main__':
    init()
