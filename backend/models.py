from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


project_members = db.Table(
    'project_members',
    db.Column('user_id', db.Integer, db.ForeignKey('users.id'), primary_key=True),
    db.Column('project_id', db.Integer, db.ForeignKey('projects.id'), primary_key=True),
    db.Column('role', db.String(20), default='member'),
    db.Column('joined_at', db.DateTime, default=datetime.utcnow)
)


class User(db.Model):
    __tablename__ = 'users'

    ROLE_SUPERADMIN = 'superadmin'
    ROLE_ADMIN = 'admin'
    ROLE_MEMBER = 'member'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    display_name = db.Column(db.String(100))
    role = db.Column(db.String(20), default='member')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    tasks_assigned = db.relationship('Task', backref='assignee', lazy='dynamic',
                                     foreign_keys='Task.assignee_id')
    tasks_created = db.relationship('Task', backref='creator', lazy='dynamic',
                                    foreign_keys='Task.creator_id')

    @property
    def is_superadmin(self):
        return self.role == self.ROLE_SUPERADMIN

    @property
    def is_admin(self):
        return self.role in (self.ROLE_SUPERADMIN, self.ROLE_ADMIN)

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'display_name': self.display_name or self.username,
            'role': self.role,
            'created_at': self.created_at.isoformat()
        }


class Project(db.Model):
    __tablename__ = 'projects'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    owner_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    owner = db.relationship('User', backref='owned_projects')
    members = db.relationship('User', secondary=project_members, backref='projects')
    tasks = db.relationship('Task', backref='project', lazy='dynamic', cascade='all, delete-orphan')

    def to_dict(self, include_members=False):
        data = {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'owner_id': self.owner_id,
            'owner_name': self.owner.display_name or self.owner.username,
            'created_at': self.created_at.isoformat(),
            'member_count': len(self.members),
            'task_count': self.tasks.count()
        }
        if include_members:
            data['members'] = [self._member_info(u) for u in self.members]
        return data

    def _member_info(self, user):
        stmt = db.select(project_members.c.role).where(
            project_members.c.user_id == user.id,
            project_members.c.project_id == self.id
        )
        role = db.session.execute(stmt).scalar() or 'member'
        return {**user.to_dict(), 'role': role}

    def get_member_role(self, user_id):
        stmt = db.select(project_members.c.role).where(
            project_members.c.user_id == user_id,
            project_members.c.project_id == self.id
        )
        return db.session.execute(stmt).scalar()


class Task(db.Model):
    __tablename__ = 'tasks'

    STATUS_OPTIONS = ['todo', 'in_progress', 'review', 'done']
    PRIORITY_OPTIONS = ['low', 'medium', 'high', 'urgent']

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(300), nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.String(20), default='todo')
    priority = db.Column(db.String(20), default='medium')
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False)
    creator_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    assignee_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    due_date = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    logs = db.relationship('OperationLog', backref='task', lazy='dynamic',
                           cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'project_id': self.project_id,
            'creator_id': self.creator_id,
            'creator_name': self.creator.display_name or self.creator.username if self.creator else None,
            'assignee_id': self.assignee_id,
            'assignee_name': (self.assignee.display_name or self.assignee.username) if self.assignee else None,
            'due_date': self.due_date.isoformat() if self.due_date else None,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class OperationLog(db.Model):
    __tablename__ = 'operation_logs'

    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    action = db.Column(db.String(50), nullable=False)
    detail = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User')

    def to_dict(self):
        return {
            'id': self.id,
            'task_id': self.task_id,
            'user_id': self.user_id,
            'user_name': self.user.display_name or self.user.username if self.user else None,
            'action': self.action,
            'detail': self.detail,
            'created_at': self.created_at.isoformat()
        }
