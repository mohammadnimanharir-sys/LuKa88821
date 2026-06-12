"""
华为云 IoTDA 应用侧指令下发 —— 使用 REST API
MQTT 应用侧接入已移除，设备数据接收使用 AMQP（amqp_handler.py）
"""
import json
import hmac
import hashlib
import requests
from datetime import datetime, timedelta


_IAM_TOKEN_CACHE = {
    'token': None,
    'expire_at': None,
}

_DEVICE_ID_MAP_CACHE = {}


def _infer_region_from_host(host):
    """从 IoTDA 主机名推断 region。
    支持设备侧域名（iotda-device）和应用侧域名（iotda-app）两种格式。
    例：
      xxx.st1.iotda-device.cn-south-1.myhuaweicloud.com -> cn-south-1
      xxx.st1.iotda-app.cn-south-1.myhuaweicloud.com   -> cn-south-1
    """
    try:
        if '.iotda-app.' in host:
            return host.split('.iotda-app.')[1].split('.myhuaweicloud')[0]
        if '.iotda-device.' in host:
            return host.split('.iotda-device.')[1].split('.myhuaweicloud')[0]
        # 兜底：取倒数第三段 (e.g. cn-south-1.myhuaweicloud.com)
        return host.split('.')[-3] if host.count('.') >= 3 else 'cn-south-1'
    except (IndexError, AttributeError):
        return 'cn-south-1'


def _iotda_endpoint(cfg, path):
    """构建 IoTDA REST API 端点 URL。

    标准/企业实例必须使用实例专属域名（HUAWEI_IOT_HOST）作为 REST API 端点，
    不能用共享实例域名 iotda.{region}.myhuaweicloud.com（网络可能不通）。
    """
    host = cfg.get('HUAWEI_IOT_HOST', '')
    if host:
        # 去掉端口号（如果有），并将设备侧域名替换为应用侧域名
        rest_host = host.split(':')[0].replace('iotda-device', 'iotda-app')
        return f'https://{rest_host}{path}'
    # 兜底：共享实例格式
    region = _infer_region_from_host(host) if host else 'cn-south-1'
    return f'https://iotda.{region}.myhuaweicloud.com{path}'


def map_cloud_status_to_device_status(cloud_status):
    if not cloud_status:
        return None
    s = str(cloud_status).upper()
    if s == 'ONLINE':
        return 'online'
    if s == 'ABNORMAL':
        return 'fault'
    if s in ('OFFLINE', 'INACTIVE', 'FROZEN'):
        return 'offline'
    return 'offline'

def _cache_get_device_id_map(key):
    item = _DEVICE_ID_MAP_CACHE.get(key)
    if not item:
        return None
    value, expire_at = item
    if expire_at and datetime.utcnow() >= expire_at:
        _DEVICE_ID_MAP_CACHE.pop(key, None)
        return None
    return value


def _cache_set_device_id_map(key, value, ttl_seconds=3600):
    expire_at = datetime.utcnow() + timedelta(seconds=int(ttl_seconds or 3600))
    _DEVICE_ID_MAP_CACHE[key] = (value, expire_at)


def _resolve_cloud_device_id(cfg, device_id):
    """
    将本地 device_id 解析为华为云设备ID。
    如果 device_id 已经包含产品ID前缀（如 69e0e3c5c00ccb6d4b4c7dba_WS63_Charger_001），
    则它本身就是华为云设备ID，直接返回，无需再查询。
    """
    if not device_id:
        return None

    # 如果 device_id 包含下划线（华为云设备ID格式：{product_id}_{node_id}），直接返回
    if '_' in (device_id or ''):
        return device_id

    cached = _cache_get_device_id_map(device_id)
    if cached:
        return cached

    try:
        from app.utils.redis_client import redis_client
        mapped = redis_client.get_json(f'iotda:device_id_map:{device_id}') or {}
        cloud_id = mapped.get('device_id')
        if cloud_id:
            _cache_set_device_id_map(device_id, cloud_id, ttl_seconds=3600)
            return cloud_id
    except Exception:
        pass

    project_id = cfg.get('HUAWEI_IOT_PROJECT_ID', '')
    if not project_id:
        return device_id

    token = _get_iam_token(cfg)
    if not token:
        return device_id

    url = _iotda_endpoint(cfg, f'/v5/iot/{project_id}/devices')
    headers = {
        'Content-Type': 'application/json',
        'X-Auth-Token': token,
    }

    for param_name in ('node_id', 'nodeId', 'device_id', 'deviceId'):
        try:
            resp = requests.get(url, headers=headers, params={param_name: device_id, 'limit': 1}, timeout=5)
            if resp.status_code != 200:
                continue
            data = resp.json()
            devices = None
            if isinstance(data, dict):
                devices = data.get('devices') or data.get('results') or data.get('data')
            elif isinstance(data, list):
                devices = data
            if not isinstance(devices, list) or not devices:
                continue
            cloud_id = devices[0].get('device_id') or devices[0].get('deviceId')
            if not cloud_id:
                continue

            _cache_set_device_id_map(device_id, cloud_id, ttl_seconds=3600)
            try:
                from app.utils.redis_client import redis_client
                redis_client.set_json(f'iotda:device_id_map:{device_id}', {'device_id': cloud_id}, ttl=3600)
            except Exception:
                pass
            print(f'[IoT] 已解析设备ID: {device_id} -> {cloud_id}')
            return cloud_id
        except Exception as e:
            print(f'[IoT] 解析设备ID异常: {e}')
            continue

    return device_id


# 业务命令名 → 华为云物模型命令名映射
# 物模型（SafetyControl 服务）已定义的命令：
#   ControlCharge  (action 参数: cutoff / resume)
#   SetThreshold   (temp_rate_limit, ripple_limit 参数)
#   ResetDevice    (reset_type 参数)
_IOTDA_COMMAND_MAP = {
    'cutoff': 'ControlCharge',
    'resume': 'ControlCharge',
    'reset':  'ResetDevice',
}


def _map_to_iotda_command(command_name):
    """将业务层命令名映射为华为云物模型命令名"""
    return _IOTDA_COMMAND_MAP.get(command_name, command_name)


def publish_command_async(device_id, request_id, command_name):
    """
    通过华为云 IoTDA 异步命令 API 下发指令（快速返回，不等待设备响应）

    使用 send_strategy=immediately：命令通过华为云 MQTT 立即推送给设备，
    HTTP 请求在设备收到命令后立刻返回（1-2 秒），不再等待设备响应。
    设备执行结果通过 AMQP 属性上报（relay_status 变化）来确认。

    POST /v5/iot/{project_id}/devices/{device_id}/async-commands
    """
    from flask import current_app
    cfg = current_app.config
    project_id = cfg.get('HUAWEI_IOT_PROJECT_ID', '')
    if not project_id:
        print('[IoT] 缺少 HUAWEI_IOT_PROJECT_ID，无法下发命令')
        return False

    cloud_device_id = _resolve_cloud_device_id(cfg, device_id) or device_id

    token = _get_iam_token(cfg)
    if not token:
        return False

    url = _iotda_endpoint(cfg, f'/v5/iot/{project_id}/devices/{cloud_device_id}/async-commands')
    headers = {
        'Content-Type': 'application/json',
        'X-Auth-Token': token,
    }
    instance_id = cfg.get('HUAWEI_IOT_INSTANCE_ID', '')
    if instance_id:
        headers['Instance-Id'] = instance_id

    iotda_command = _map_to_iotda_command(command_name)
    paras = {'request_id': request_id}
    if iotda_command == 'ControlCharge':
        paras['action'] = command_name  # cutoff / resume
    elif iotda_command == 'ResetDevice':
        paras['reset_type'] = 'soft'

    body = {
        'service_id': 'SafetyControl',
        'command_name': iotda_command,
        'paras': paras,
        'send_strategy': 'immediately',  # 立即推送，不等设备响应
    }

    try:
        resp = requests.post(url, headers=headers, json=body, timeout=10)
        if resp.status_code in (200, 201):
            resp_data = resp.json()
            cmd_id = resp_data.get('command_id', 'unknown')
            print(f'[IoT] 异步命令已推送: device={cloud_device_id}, command={command_name}, cmd_id={cmd_id}')
            return True
        # 异步命令也失败 → 最后兜底：存入 Redis 等待设备上线
        print(f'[IoT] 异步命令失败({resp.status_code}): {resp.text[:200]}，尝试 Redis 缓存')
        _cache_command_for_retry(cloud_device_id, command_name, request_id, paras)
        return True  # 仍然返回 True，前端会继续等待
    except requests.exceptions.Timeout:
        print(f'[IoT] 异步命令请求超时(10s)，尝试 Redis 缓存')
        _cache_command_for_retry(cloud_device_id, command_name, request_id, paras)
        return True
    except Exception as e:
        print(f'[IoT] 异步命令异常: {e}，尝试 Redis 缓存')
        _cache_command_for_retry(cloud_device_id, command_name, request_id, paras)
        return True


def _cache_command_for_retry(cloud_device_id, command_name, request_id, paras):
    """命令无法发送时，存入 Redis，等设备上线后通过 AMQP 状态变更触发重发"""
    try:
        from app.utils.redis_client import redis_client
        import time as _time
        pending_key = f'pending_command:{cloud_device_id}'
        pending_data = {
            'command': command_name,
            'request_id': request_id,
            'payload': paras,
            'created_at': int(_time.time()),
        }
        redis_client.set_json(pending_key, pending_data, ttl=86400)
        print(f'[IoT] 命令已缓存到 Redis，等待设备上线: {pending_key}')
    except Exception as e2:
        print(f'[IoT] Redis 缓存命令失败: {e2}')


def publish_command(device_id, request_id, command_name):
    """
    通过华为云 IoTDA REST API 向设备下发同步命令（MQTT 设备专用）
    POST /v5/iot/{project_id}/devices/{device_id}/commands

    注意：MQTT 设备不支持异步命令 API（async-commands），只能使用本同步命令 API。
    调用方应使用后台线程调用本函数，避免阻塞 HTTP 响应。
    """
    from flask import current_app
    cfg = current_app.config

    access_key = cfg['HUAWEI_IOT_ACCESS_KEY']
    access_secret = cfg['HUAWEI_IOT_ACCESS_SECRET']
    project_id = cfg.get('HUAWEI_IOT_PROJECT_ID', '')

    if not project_id:
        print('[IoT] 缺少 HUAWEI_IOT_PROJECT_ID，无法下发命令')
        return False

    cloud_device_id = _resolve_cloud_device_id(cfg, device_id) or device_id

    url = _iotda_endpoint(cfg, f'/v5/iot/{project_id}/devices/{cloud_device_id}/commands')

    token = _get_iam_token(cfg)
    if not token:
        return False

    headers = {
        'Content-Type': 'application/json',
        'X-Auth-Token': token,
    }
    instance_id = cfg.get('HUAWEI_IOT_INSTANCE_ID', '')
    if instance_id:
        headers['Instance-Id'] = instance_id
        print(f'[IoT] 携带 Instance-Id: {instance_id}')

    # 业务层命令名（cutoff/resume/reset）→ 华为云物模型命令名
    iotda_command = _map_to_iotda_command(command_name)

    # 构造物模型命令参数
    paras = {'request_id': request_id}
    if iotda_command == 'ControlCharge':
        paras['action'] = command_name  # cutoff / resume
    elif iotda_command == 'ResetDevice':
        paras['reset_type'] = 'soft'

    body = {
        'service_id': 'SafetyControl',
        'command_name': iotda_command,
        'paras': paras,
    }

    try:
        resp = requests.post(url, headers=headers, json=body, timeout=20)
        if resp.status_code in (200, 201):
            print(f'[IoT] 命令下发成功(同步): device={device_id}, command={command_name}, '
                  f'iotda={iotda_command}, response={resp.text[:200]}')
            return True
        # 同步命令失败（设备离线/HTTP错误）
        # 注意：MQTT 设备不支持异步命令 API，这里不降级
        print(f'[IoT] 同步命令失败({resp.status_code}): {resp.text[:200]}')
        return False
    except requests.exceptions.Timeout:
        print(f'[IoT] 同步命令超时(20s): device={device_id}, command={command_name}，'
              f'设备可能未响应，依赖 AMQP 属性上报确认')
        return False
    except Exception as e:
        print(f'[IoT] 命令下发异常: {e}')
        return False


def _publish_command_async(url, headers, body, command_name, device_id=''):
    """降级方案：使用异步命令（设备上线后自动执行）
    
    华为云 IoTDA 异步命令 API 格式：
    POST /v5/iot/{project_id}/devices/{device_id}/async-commands
    - expire_time: 整数（秒），不是 ISO 字符串！
    - send_strategy: 必填，immediately=立即发送，delay=等设备上报数据时发送
    - paras: 必填
    """
    import time as _time
    async_url = url.replace('/commands', '/async-commands')
    
    # expire_time: 缓存时长（秒），默认24小时(86400秒)，最大2天(172800秒)
    # 设置为0或不传，则默认86400秒
    # send_strategy=immediately 时 expire_time 被忽略
    # 这里用 delay 策略，等设备上报数据时自动送达
    async_body = {
        'service_id': body.get('service_id', ''),
        'command_name': body.get('command_name', ''),
        'paras': body.get('paras', {}),
        'expire_time': 86400,  # 整数秒，不是 ISO 字符串！
        'send_strategy': 'delay',  # 等设备上报数据时送达（更适合设备不在线场景）
    }
    print(f'[IoT] 异步命令请求: {async_body}')
    try:
        resp = requests.post(async_url, headers=headers, json=async_body, timeout=20)
        if resp.status_code in (200, 201):
            print(f'[IoT] 异步命令下发成功: {resp.text[:200]}')
            return True
        print(f'[IoT] 异步命令失败({resp.status_code}): {resp.text[:200]}')
    except Exception as e:
        print(f'[IoT] 异步命令异常: {e}')

    # 最后的降级：存入 Redis，等设备上线后通过 AMQP 状态变更事件触发重发
    try:
        from app.utils.redis_client import redis_client
        if not device_id:
            print('[IoT] 无法缓存命令：device_id 为空')
            return False
        pending_key = f'pending_command:{device_id}'
        pending_data = {
            'command': command_name,
            'request_id': body.get('paras', {}).get('request_id', str(_time.time())),
            'payload': body.get('paras', {}),
            'created_at': int(_time.time()),
        }
        redis_client.set_json(pending_key, pending_data, ttl=86400)
        print(f'[IoT] 命令已缓存到 Redis，等待设备上线后执行: {pending_key}')
        return True
    except Exception as e2:
        print(f'[IoT] Redis 缓存命令失败: {e2}')
        return False


def _get_iam_token(cfg):
    """获取华为云 IAM Token（用于 REST API 鉴权）"""
    now = datetime.utcnow()
    if _IAM_TOKEN_CACHE['token'] and _IAM_TOKEN_CACHE['expire_at'] and now < _IAM_TOKEN_CACHE['expire_at']:
        return _IAM_TOKEN_CACHE['token']

    iam_url = 'https://iam.myhuaweicloud.com/v3/auth/tokens'
    body = {
        'auth': {
            'identity': {
                'methods': ['hw_ak_sk'],
                'hw_ak_sk': {
                    'access': {'key': cfg['HUAWEI_IOT_ACCESS_KEY']},
                    'secret': {'key': cfg['HUAWEI_IOT_ACCESS_SECRET']},
                }
            },
            'scope': {
                'project': {'name': cfg.get('HUAWEI_IAM_PROJECT', 'cn-south-1')}
            }
        }
    }
    try:
        resp = requests.post(iam_url, json=body, timeout=20)
        if resp.status_code == 201:
            token = resp.headers.get('X-Subject-Token')
            if token:
                _IAM_TOKEN_CACHE['token'] = token
                _IAM_TOKEN_CACHE['expire_at'] = now + timedelta(minutes=30)
            return token
        print(f'[IAM] 获取 Token 失败: {resp.status_code} {resp.text}')
        return None
    except Exception as e:
        print(f'[IAM] 请求异常: {e}')
        return None


def query_device(device_id):
    """
    查询 IoTDA 平台设备详情（包含 status）
    GET /v5/iot/{project_id}/devices/{device_id}
    熔断期间直接返回 None，不发起任何网络请求。
    """
    # 熔断检查——在最入口拦截，避免任何网络IO
    if not _huawei_api_available():
        return None

    from flask import current_app
    cfg = current_app.config
    project_id = cfg.get('HUAWEI_IOT_PROJECT_ID', '')
    if not project_id:
        print('[IoT] 缺少 HUAWEI_IOT_PROJECT_ID，无法查询设备信息')
        return None

    token = _get_iam_token(cfg)
    if not token:
        return None

    cloud_device_id = _resolve_cloud_device_id(cfg, device_id) or device_id
    url = _iotda_endpoint(cfg, f'/v5/iot/{project_id}/devices/{cloud_device_id}')
    headers = {
        'Content-Type': 'application/json',
        'X-Auth-Token': token,
    }
    try:
        resp = requests.get(url, headers=headers, timeout=20)
        if resp.status_code == 200:
            return resp.json()
        print(f'[IoT] 查询设备失败: {resp.status_code} {resp.text}')
        return None
    except Exception as e:
        print(f'[IoT] 查询设备异常: {e}')
        return None


_DEVICE_STATUS_MEM_CACHE = {}  # {device_id: {'status': str, 'ts': float}}

# 华为云 API 全局熔断器：连续失败 _CB_THRESHOLD 次后，冷却 _CB_COOLDOWN 秒内直接返回 None
_CB_FAILURES = 0
_CB_LAST_FAIL_TS = 0.0
_CB_THRESHOLD = 3      # 连续失败几次触发熔断
_CB_COOLDOWN = 600     # 冷却时间 600 秒（10 分钟）


def _huawei_api_available():
    """检查华为云 API 当前是否可用（未被熔断）"""
    global _CB_FAILURES
    import time as _time
    if _CB_FAILURES < _CB_THRESHOLD:
        return True
    now = _time.time()
    if now - _CB_LAST_FAIL_TS >= _CB_COOLDOWN:
        _CB_FAILURES = 0
        return True
    return False


def _record_huawei_api_failure():
    """记录一次华为云 API 失败"""
    global _CB_FAILURES, _CB_LAST_FAIL_TS
    import time as _time
    _CB_FAILURES += 1
    _CB_LAST_FAIL_TS = _time.time()
    if _CB_FAILURES == _CB_THRESHOLD:
        print(f'[IoT] 华为云 API 连续 {_CB_THRESHOLD} 次失败，触发熔断 {_CB_COOLDOWN}s')


def _record_huawei_api_success():
    """记录华为云 API 成功，重置失败计数"""
    global _CB_FAILURES
    _CB_FAILURES = 0


def query_device_cloud_status(device_id):
    """返回 IoTDA 平台 status 原始值（ONLINE/OFFLINE/ABNORMAL/INACTIVE/FROZEN）
    带内存缓存（60 秒），避免频繁调用华为云 API。
    熔断期间直接返回 None（由调用方用 AMQP 数据兜底）。
    """
    import time as _time
    now = _time.time()

    # 熔断检查
    if not _huawei_api_available():
        return None

    cached = _DEVICE_STATUS_MEM_CACHE.get(device_id)
    if cached and (now - cached['ts']) < 60:
        return cached['status']

    try:
        data = query_device(device_id)
        status = None
        if isinstance(data, dict):
            status = data.get('status')
            if status:
                _record_huawei_api_success()

        if not status:
            _record_huawei_api_failure()

        _DEVICE_STATUS_MEM_CACHE[device_id] = {'status': status, 'ts': now}
        return status
    except Exception:
        _record_huawei_api_failure()
        _DEVICE_STATUS_MEM_CACHE[device_id] = {'status': None, 'ts': now}
        return None
