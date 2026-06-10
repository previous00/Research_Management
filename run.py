"""
团队协作系统 - 启动入口
运行方式: 在项目根目录下执行 python run.py
访问地址: http://localhost:5002
"""
import sys
import os

backend_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'backend')
sys.path.insert(0, backend_dir)
os.chdir(backend_dir)

from app import app

if __name__ == '__main__':
    print('=' * 50)
    print('  团队协作系统已启动')
    print('  访问地址: http://localhost:5002')
    print('  按 Ctrl+C 停止服务')
    print('=' * 50)
    app.run(debug=True, port=5002, host='127.0.0.1', use_reloader=False)
