"""
更新 main.py 为入口（兼容旧文件）
"""
from run import app, socketio

if __name__ == '__main__':
    socketio.run(app, host='0.0.0.0', port=5000)
# conda activate bearpi && python main.py
