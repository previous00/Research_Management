import os
from datetime import datetime, timedelta
from functools import wraps

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from flask_jwt_extended import (
    JWTManager, create_access_token, jwt_required, get_jwt_identity
)

from config import Config

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
from models import db, User, Equipment, Reservation

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
CORS(app)
jwt = JWTManager(app)


def admin_required(fn):
    @wraps(fn)
    @jwt_required()
    def wrapper(*args, **kwargs):
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        if not user or user.role != 'admin':
            return jsonify({'message': '需要管理员权限'}), 403
        return fn(*args, **kwargs)
    return wrapper


# ==================== 认证接口 ====================

@app.route('/api/auth/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()

    if not username or not password:
        return jsonify({'message': '用户名和密码不能为空'}), 400

    if len(username) < 3 or len(username) > 20:
        return jsonify({'message': '用户名长度需在3-20个字符之间'}), 400

    if len(password) < 6:
        return jsonify({'message': '密码长度不能少于6个字符'}), 400

    if User.query.filter_by(username=username).first():
        return jsonify({'message': '用户名已存在'}), 400

    user = User(username=username, role='user')
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    return jsonify({'message': '注册成功'}), 201


@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()

    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return jsonify({'message': '用户名或密码错误'}), 401

    token = create_access_token(
        identity=str(user.id),
        expires_delta=timedelta(seconds=app.config['JWT_ACCESS_TOKEN_EXPIRES'])
    )
    return jsonify({
        'token': token,
        'user': user.to_dict()
    })


# ==================== 设备接口 ====================

@app.route('/api/equipment', methods=['GET'])
def get_equipment_list():
    search = request.args.get('search', '').strip()
    eq_type = request.args.get('type', '').strip()

    query = Equipment.query

    if search:
        query = query.filter(Equipment.name.contains(search))
    if eq_type:
        query = query.filter(Equipment.type == eq_type)

    equipment_list = query.order_by(Equipment.id.asc()).all()
    return jsonify([e.to_dict() for e in equipment_list])


@app.route('/api/equipment/types', methods=['GET'])
def get_equipment_types():
    types = db.session.query(Equipment.type).distinct().all()
    return jsonify([t[0] for t in types])


@app.route('/api/equipment/<int:eq_id>', methods=['GET'])
def get_equipment_detail(eq_id):
    equipment = Equipment.query.get_or_404(eq_id)
    return jsonify(equipment.to_dict())


@app.route('/api/equipment', methods=['POST'])
@admin_required
def create_equipment():
    data = request.get_json()
    name = data.get('name', '').strip()
    eq_type = data.get('type', '').strip()

    if not name or not eq_type:
        return jsonify({'message': '设备名称和类型不能为空'}), 400

    equipment = Equipment(
        name=name,
        type=eq_type,
        model=data.get('model', ''),
        status=data.get('status', 'available'),
        location=data.get('location', ''),
        description=data.get('description', '')
    )
    db.session.add(equipment)
    db.session.commit()

    return jsonify({'message': '设备添加成功', 'equipment': equipment.to_dict()}), 201


@app.route('/api/equipment/<int:eq_id>', methods=['PUT'])
@admin_required
def update_equipment(eq_id):
    equipment = Equipment.query.get_or_404(eq_id)
    data = request.get_json()

    if 'name' in data:
        equipment.name = data['name'].strip()
    if 'type' in data:
        equipment.type = data['type'].strip()
    if 'model' in data:
        equipment.model = data['model']
    if 'status' in data:
        equipment.status = data['status']
    if 'location' in data:
        equipment.location = data['location']
    if 'description' in data:
        equipment.description = data['description']

    equipment.updated_at = datetime.utcnow()
    db.session.commit()

    return jsonify({'message': '设备更新成功', 'equipment': equipment.to_dict()})


@app.route('/api/equipment/<int:eq_id>', methods=['DELETE'])
@admin_required
def delete_equipment(eq_id):
    equipment = Equipment.query.get_or_404(eq_id)
    db.session.delete(equipment)
    db.session.commit()
    return jsonify({'message': '设备删除成功'})


@app.route('/api/equipment/<int:eq_id>/status', methods=['PUT'])
@admin_required
def update_equipment_status(eq_id):
    equipment = Equipment.query.get_or_404(eq_id)
    data = request.get_json()
    status = data.get('status')

    if status not in ('available', 'in_use', 'maintenance'):
        return jsonify({'message': '无效的状态值'}), 400

    equipment.status = status
    equipment.updated_at = datetime.utcnow()
    db.session.commit()

    return jsonify({'message': '状态更新成功', 'equipment': equipment.to_dict()})


# ==================== 预约接口 ====================

@app.route('/api/reservations', methods=['POST'])
@jwt_required()
def create_reservation():
    user_id = get_jwt_identity()
    data = request.get_json()

    equipment_id = data.get('equipment_id')
    start_time = data.get('start_time')
    end_time = data.get('end_time')
    purpose = data.get('purpose', '').strip()
    duration = data.get('duration', 0)

    if not all([equipment_id, start_time, end_time]):
        return jsonify({'message': '请填写完整的预约信息'}), 400

    if not purpose:
        return jsonify({'message': '请填写使用目的'}), 400

    equipment = Equipment.query.get(equipment_id)
    if not equipment:
        return jsonify({'message': '设备不存在'}), 404

    if equipment.status != 'available':
        return jsonify({'message': '该设备当前不可预约'}), 400

    try:
        start_dt = datetime.fromisoformat(start_time)
        end_dt = datetime.fromisoformat(end_time)
    except ValueError:
        return jsonify({'message': '时间格式错误'}), 400

    if start_dt >= end_dt:
        return jsonify({'message': '结束时间必须晚于开始时间'}), 400

    if start_dt < datetime.now():
        return jsonify({'message': '开始时间不能早于当前时间'}), 400

    conflict = Reservation.query.filter(
        Reservation.equipment_id == equipment_id,
        Reservation.status.in_(['pending', 'approved']),
        Reservation.start_time < end_dt,
        Reservation.end_time > start_dt
    ).first()

    if conflict:
        return jsonify({
            'message': f'时间冲突：该设备在 {conflict.start_time.strftime("%Y-%m-%d %H:%M")} '
                       f'至 {conflict.end_time.strftime("%Y-%m-%d %H:%M")} 已被预约'
        }), 409

    reservation = Reservation(
        user_id=int(user_id),
        equipment_id=equipment_id,
        start_time=start_dt,
        end_time=end_dt,
        purpose=purpose,
        duration=float(duration) if duration else 0
    )
    db.session.add(reservation)
    db.session.commit()

    return jsonify({'message': '预约提交成功', 'reservation': reservation.to_dict()}), 201


@app.route('/api/reservations', methods=['GET'])
@jwt_required()
def get_reservations():
    user_id = get_jwt_identity()
    user = User.query.get(int(user_id))

    status_filter = request.args.get('status', '').strip()

    if user.role == 'admin':
        query = Reservation.query
    else:
        query = Reservation.query.filter_by(user_id=int(user_id))

    if status_filter:
        query = query.filter(Reservation.status == status_filter)

    reservations = query.order_by(Reservation.created_at.desc()).all()
    return jsonify([r.to_dict() for r in reservations])


@app.route('/api/reservations/<int:res_id>/status', methods=['PUT'])
@admin_required
def update_reservation_status(res_id):
    reservation = Reservation.query.get_or_404(res_id)
    data = request.get_json()
    status = data.get('status')
    reject_reason = data.get('reject_reason', '').strip()

    if status not in ('approved', 'rejected'):
        return jsonify({'message': '无效的审批状态'}), 400

    if status == 'rejected' and not reject_reason:
        return jsonify({'message': '请填写驳回原因'}), 400

    if status == 'approved':
        conflict = Reservation.query.filter(
            Reservation.equipment_id == reservation.equipment_id,
            Reservation.id != reservation.id,
            Reservation.status == 'approved',
            Reservation.start_time < reservation.end_time,
            Reservation.end_time > reservation.start_time
        ).first()
        if conflict:
            return jsonify({
                'message': f'审批失败：该时间段与已通过的预约(ID:{conflict.id})存在冲突'
            }), 409

    reservation.status = status
    if status == 'rejected':
        reservation.reject_reason = reject_reason
    db.session.commit()

    return jsonify({'message': '审批成功', 'reservation': reservation.to_dict()})


# ==================== 初始化 ====================

def init_db():
    db_path = os.path.join(BASE_DIR, 'lab_equipment.db')
    db_exists = os.path.exists(db_path)

    db.create_all()

    # Migrate: add new columns to reservations table if missing
    import sqlite3
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("PRAGMA table_info(reservations)")
    columns = [col[1] for col in cursor.fetchall()]
    if 'purpose' not in columns:
        cursor.execute("ALTER TABLE reservations ADD COLUMN purpose VARCHAR(500) DEFAULT ''")
    if 'duration' not in columns:
        cursor.execute("ALTER TABLE reservations ADD COLUMN duration FLOAT DEFAULT 0")
    if 'reject_reason' not in columns:
        cursor.execute("ALTER TABLE reservations ADD COLUMN reject_reason VARCHAR(500) DEFAULT ''")
    conn.commit()
    conn.close()

    if db_exists:
        user_count = User.query.count()
        eq_count = Equipment.query.count()
        print(f'[数据库] 已有数据库加载完成，用户数: {user_count}，设备数: {eq_count}')
    else:
        print('[数据库] 首次启动，初始化数据库...')

    if not User.query.filter_by(username='admin').first():
        admin = User(username='admin', role='admin')
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        print('[数据库] 已创建默认管理员账户')

    if Equipment.query.count() == 0:
        sample_equipment = [
            Equipment(name='高效液相色谱仪', type='分析仪器', model='Agilent 1260',
                      status='available', location='A栋201室',
                      description='用于化合物分离和定量分析，配备紫外检测器'),
            Equipment(name='扫描电子显微镜', type='显微镜', model='ZEISS Sigma 300',
                      status='available', location='B栋105室',
                      description='高分辨率扫描电镜，可进行形貌观察和元素分析'),
            Equipment(name='超速离心机', type='离心设备', model='Beckman Optima XPN',
                      status='in_use', location='A栋305室',
                      description='最高转速100000rpm，用于亚细胞组分分离'),
            Equipment(name='实时荧光定量PCR仪', type='分子生物学', model='Bio-Rad CFX96',
                      status='available', location='C栋102室',
                      description='96孔板，支持多重荧光检测，用于基因表达分析'),
            Equipment(name='紫外可见分光光度计', type='分析仪器', model='Shimadzu UV-2600',
                      status='maintenance', location='A栋203室',
                      description='波长范围185-900nm，用于溶液浓度测定'),
        ]
        db.session.add_all(sample_equipment)
        db.session.commit()
        print('[数据库] 已插入示例设备数据')


if __name__ == '__main__':
    import os
    frontend_dir = os.path.join(os.path.dirname(BASE_DIR), 'frontend')

    @app.route('/')
    def serve_frontend():
        return send_from_directory(frontend_dir, 'index.html')

    @app.route('/<path:filename>')
    def serve_static(filename):
        return send_from_directory(frontend_dir, filename)

    with app.app_context():
        init_db()

    print('\n[启动] 服务已启动: http://127.0.0.1:5000')
    print('[启动] 按 Ctrl+C 停止服务\n')

    try:
        app.run(debug=True, port=5000, host='127.0.0.1')
    except Exception as e:
        print(f'\n[错误] 启动失败: {e}')
        input('按回车键退出...')
