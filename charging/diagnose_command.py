"""
诊断脚本：测试华为云 IoTDA 命令下发
运行此脚本前，请确保：
1. 001.py 设备模拟程序正在运行（设备在线）
2. 后端 .env 配置正确
"""
import sys
import os

# 添加后端路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'back'))

from flask import Flask
from app.extensions import db
from app.services.iot.mqtt_handler import publish_command, _get_iam_token, _iotda_endpoint, _resolve_cloud_device_id
from app.models.command import Command

# 创建 Flask app 上下文
app = Flask(__name__)

# 从 .env 加载配置
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), 'back', '.env'))

app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['HUAWEI_IOT_HOST'] = os.getenv('HUAWEI_IOT_HOST')
app.config['HUAWEI_IOT_ACCESS_KEY'] = os.getenv('HUAWEI_IOT_ACCESS_KEY')
app.config['HUAWEI_IOT_ACCESS_SECRET'] = os.getenv('HUAWEI_IOT_ACCESS_SECRET')
app.config['HUAWEI_IOT_PROJECT_ID'] = os.getenv('HUAWEI_IOT_PROJECT_ID')
app.config['HUAWEI_IAM_PROJECT'] = os.getenv('HUAWEI_IAM_PROJECT', 'cn-south-1')

db.init_app(app)

with app.app_context():
    # 测试1：获取 IAM Token
    print("=" * 60)
    print("测试1：获取 IAM Token")
    print("=" * 60)
    token = _get_iam_token(app.config)
    if token:
        print(f"✅ Token 获取成功: {token[:20]}...")
    else:
        print("❌ Token 获取失败")
        sys.exit(1)

    # 测试2：查询设备状态
    print("\n" + "=" * 60)
    print("测试2：查询设备云端状态")
    print("=" * 60)
    from app.services.iot.mqtt_handler import query_device_cloud_status
    # 使用 001.py 中的设备 device_id
    test_device_id = "WS63_Charger_001"
    status = query_device_cloud_status(test_device_id)
    print(f"设备 {test_device_id} 云端状态: {status}")

    # 测试3：解析 cloud_device_id
    print("\n" + "=" * 60)
    print("测试3：解析云端设备 ID")
    print("=" * 60)
    cloud_id = _resolve_cloud_device_id(app.config, test_device_id)
    print(f"本地 device_id: {test_device_id}")
    print(f"云端 device_id: {cloud_id}")

    # 测试4：下发命令（需要设备在线）
    print("\n" + "=" * 60)
    print("测试4：下发 ControlCharge 命令（cutoff）")
    print("=" * 60)
    from app.models.device import Device
    device = Device.query.filter_by(device_id=test_device_id).first()
    if device:
        print(f"找到设备记录: id={device.id}, device_id={device.device_id}")
        result = publish_command(test_device_id, "test-request-id", {'command': 'cutoff', 'request_id': 'test-request-id'})
        print(f"命令下发结果: {'✅ 成功' if result else '❌ 失败'}")
    else:
        print(f"❌ 数据库中未找到设备 {test_device_id}")

    print("\n诊断完成。")
