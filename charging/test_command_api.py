"""
IoTDA 命令下发直接测试脚本
不依赖 Flask，直接调用华为云 API，打印完整请求/响应
"""
import requests
import json
import hmac
import hashlib
from datetime import datetime, timedelta

# ====== 从 .env 读取配置 ======
import re

def load_env(path='back/.env'):
    config = {}
    try:
        with open(path) as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                if '=' in line:
                    k, v = line.split('=', 1)
                    # 去掉引号
                    v = v.strip().strip('"').strip("'")
                    config[k.strip()] = v
    except Exception as e:
        print(f'读取 .env 失败: {e}')
    return config

cfg = load_env()

ACCESS_KEY = cfg.get('HUAWEI_IOT_ACCESS_KEY', '')
ACCESS_SECRET = cfg.get('HUAWEI_IOT_ACCESS_SECRET', '')
PROJECT_ID = cfg.get('HUAWEI_IOT_PROJECT_ID', '')
INSTANCE_ID = cfg.get('HUAWEI_IOT_INSTANCE_ID', '')
IAM_PROJECT = cfg.get('HUAWEI_IAM_PROJECT', 'cn-south-1')
IOT_HOST = cfg.get('HUAWEI_IOT_HOST', '')

print('=' * 60)
print('配置信息')
print('=' * 60)
print(f'HOST: {IOT_HOST}')
print(f'PROJECT_ID: {PROJECT_ID}')
print(f'INSTANCE_ID: {INSTANCE_ID}')
print(f'ACCESS_KEY: {ACCESS_KEY[:8] if ACCESS_KEY else "(空)"}...')
print()

if not all([ACCESS_KEY, ACCESS_SECRET, PROJECT_ID]):
    print('❌ 配置不完整，请检查 back/.env')
    exit(1)

# ====== 获取 IAM Token ======
def get_iam_token():
    url = 'https://iam.myhuaweicloud.com/v3/auth/tokens'
    body = {
        'auth': {
            'identity': {
                'methods': ['hw_ak_sk'],
                'hw_ak_sk': {
                    'access': {'key': ACCESS_KEY},
                    'secret': {'key': ACCESS_SECRET},
                }
            },
            'scope': {
                'project': {'name': IAM_PROJECT}
            }
        }
    }
    try:
        resp = requests.post(url, json=body, timeout=20)
        print(f'IAM Token 响应: {resp.status_code}')
        if resp.status_code == 201:
            token = resp.headers.get('X-Subject-Token')
            return token
        else:
            print(f'  ❌ 失败: {resp.text[:300]}')
            return None
    except Exception as e:
        print(f'  ❌ 异常: {e}')
        return None

print('=' * 60)
print('步骤1: 获取 IAM Token')
print('=' * 60)
token = get_iam_token()
if not token:
    print('❌ 无法获取 Token，请检查 ACCESS_KEY/ACCESS_SECRET')
    exit(1)
print(f'✅ Token 获取成功: {token[:30]}...')
print()

# ====== 构造 REST API 端点 ======
def iotda_endpoint(path):
    host = IOT_HOST.split(':')[0] if IOT_HOST else ''
    rest_host = host.replace('iotda-device', 'iotda-app')
    return f'https://{rest_host}{path}'

# ====== 查询设备云端状态 ======
def query_device_status(device_id):
    url = iotda_endpoint(f'/v5/iot/{PROJECT_ID}/devices/{device_id}')
    headers = {
        'Content-Type': 'application/json',
        'X-Auth-Token': token,
    }
    if INSTANCE_ID:
        headers['Instance-Id'] = INSTANCE_ID
    try:
        resp = requests.get(url, headers=headers, timeout=20)
        print(f'查询设备响应: {resp.status_code}')
        if resp.status_code == 200:
            data = resp.json()
            status = data.get('status')
            print(f'  设备状态: {status}')
            print(f'  设备ID: {data.get("device_id", "")}')
            print(f'  节点ID: {data.get("node_id", "")}')
            return data
        else:
            print(f'  ❌ 失败: {resp.text[:300]}')
            return None
    except Exception as e:
        print(f'  ❌ 异常: {e}')
        return None

# ====== 下发同步命令 ======
def send_sync_command(device_id, service_id, command_name, paras):
    url = iotda_endpoint(f'/v5/iot/{PROJECT_ID}/devices/{device_id}/commands')
    headers = {
        'Content-Type': 'application/json',
        'X-Auth-Token': token,
    }
    if INSTANCE_ID:
        headers['Instance-Id'] = INSTANCE_ID
    body = {
        'service_id': service_id,
        'command_name': command_name,
        'paras': paras,
    }
    print(f'请求 URL: {url}')
    print(f'请求 Headers: {json.dumps({k: v if k != "X-Auth-Token" else v[:20]+"..." for k, v in headers.items()})}')
    print(f'请求 Body: {json.dumps(body, ensure_ascii=False)}')
    try:
        resp = requests.post(url, headers=headers, json=body, timeout=20)
        print(f'响应状态码: {resp.status_code}')
        print(f'响应内容: {resp.text[:500]}')
        return resp
    except Exception as e:
        print(f'❌ 异常: {e}')
        return None

# ====== 主测试流程 ======
if __name__ == '__main__':
    # 测试设备 ID（从 001.py 的 USERNAME 来）
    test_device = '69e0e3c5c00ccb6d4b4c7dba_WS63_Charger_001'

    print('=' * 60)
    print(f'步骤2: 查询设备云端状态: {test_device}')
    print('=' * 60)
    device_info = query_device_status(test_device)
    print()

    if device_info:
        cloud_device_id = device_info.get('device_id', test_device)
        status = device_info.get('status', '')
        if status != 'ONLINE':
            print(f'⚠️ 设备状态为 {status}，命令只能以异步方式下发')
            print('   请确保 001.py 正在运行，且成功连接到华为云')
            print()
        else:
            print('✅ 设备在线，可以下发同步命令')
            print()

        # 步骤3：下发测试命令
        print('=' * 60)
        print('步骤3: 下发 ControlCharge(cutoff) 命令')
        print('=' * 60)
        import time
        test_request_id = str(int(time.time()))
        paras = {
            'action': 'cutoff',   # ControlCharge 命令的参数
            'request_id': test_request_id,
        }
        resp = send_sync_command(cloud_device_id, 'SafetyControl', 'ControlCharge', paras)
        print()

        if resp and resp.status_code not in (200, 201):
            print('=' * 60)
            print('同步命令失败，尝试异步命令接口...')
            print('=' * 60)
            async_url = iotda_endpoint(f'/v5/iot/{PROJECT_ID}/devices/{cloud_device_id}/async-commands')
            async_body = {
                'service_id': 'SafetyControl',
                'command_name': 'ControlCharge',
                'paras': {'action': 'cutoff', 'request_id': test_request_id},
                'expire_time': (datetime.utcnow() + timedelta(hours=24)).isoformat() + 'Z',
            }
            async_headers = {
                'Content-Type': 'application/json',
                'X-Auth-Token': token,
            }
            if INSTANCE_ID:
                async_headers['Instance-Id'] = INSTANCE_ID
            print(f'异步命令 URL: {async_url}')
            print(f'异步命令 Body: {json.dumps(async_body, ensure_ascii=False)}')
            try:
                async_resp = requests.post(async_url, headers=async_headers, json=async_body, timeout=20)
                print(f'异步响应状态码: {async_resp.status_code}')
                print(f'异步响应内容: {async_resp.text[:500]}')
            except Exception as e:
                print(f'异步命令异常: {e}')
    else:
        print('❌ 无法查询到设备信息，请检查:')
        print('  1. DEVICE_ID 是否正确')
        print('  2. PROJECT_ID 是否正确')
        print('  3. INSTANCE_ID 是否正确（专业版必须填写）')
        print('  4. 设备是否已在华为云注册')
