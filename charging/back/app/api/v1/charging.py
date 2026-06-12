"""
充电记录 API
"""
import csv
import io
from flask import Blueprint, request, make_response
from flask_jwt_extended import jwt_required
from app.utils.jwt_identity import current_user_id, current_user_role
from app.extensions import db
from app.models.charging_record import ChargingRecord, ChargingData
from app.models.device import Device
from app.utils.response import success, error, paginate

charging_bp = Blueprint('charging', __name__)


@charging_bp.get('/summary')
@jwt_required()
def charging_summary():
    user_role = current_user_role()
    if user_role == 'property':
        records = ChargingRecord.query.all()
    else:
        user_id = current_user_id()
        records = ChargingRecord.query.filter_by(user_id=user_id).all()

    total = 0.0
    for r in records:
        if r.energy_kwh is not None and r.energy_kwh > 0:
            total += float(r.energy_kwh)
        elif r.duration and r.duration > 0:
            # 如果没有 energy_kwh，尝试通过 ChargingData 计算
            dps = ChargingData.query.filter_by(record_id=r.id).all()
            if dps:
                powers = []
                for dp in dps:
                    if dp.power is not None:
                        powers.append(float(dp.power))
                    elif dp.voltage is not None and dp.current is not None:
                        powers.append(float(dp.voltage) * float(dp.current))
                if powers:
                    avg_power = sum(powers) / len(powers)
                    total += avg_power * (float(r.duration) / 3600.0) / 1000.0

    return success({'total_energy_kwh': round(total, 3)})


@charging_bp.get('/records')
@jwt_required()
def list_records():
    user_role  = current_user_role()
    page       = int(request.args.get('page', 1))
    page_size  = int(request.args.get('page_size', 20))
    device_id  = request.args.get('device_id')
    start_date = request.args.get('start_date')
    end_date   = request.args.get('end_date')

    # 物业用户看全部记录，普通用户只看自己的
    if user_role == 'property':
        q = ChargingRecord.query
    else:
        user_id = current_user_id()
        q = ChargingRecord.query.filter_by(user_id=user_id)

    if device_id:
        dev = Device.query.filter_by(device_id=device_id).first()
        if dev:
            q = q.filter_by(device_id=dev.id)

    if start_date:
        q = q.filter(ChargingRecord.start_time >= start_date)
    if end_date:
        # 使用字符串拼接，兼容 Date 对象
        q = q.filter(ChargingRecord.start_time <= end_date + ' 23:59:59')

    q = q.order_by(ChargingRecord.start_time.desc())
    total   = q.count()
    records = q.offset((page - 1) * page_size).limit(page_size).all()

    return paginate([r.to_dict() for r in records], total, page, page_size)


@charging_bp.get('/records/<int:record_id>')
@jwt_required()
def get_record(record_id):
    user_role = current_user_role()
    record  = ChargingRecord.query.get_or_404(record_id)

    # 普通用户只能看自己的记录，物业用户可以看所有记录
    if user_role != 'property' and record.user_id != current_user_id():
        return error('无权访问', 403, 403)

    return success(record.to_dict())


@charging_bp.get('/history-data')
@jwt_required()
def get_history_data():
    user_role   = current_user_role()
    record_id = request.args.get('record_id')
    limit      = request.args.get('limit', type=int)  # 可选，限制返回条数

    if not record_id:
        return error('缺少 record_id 参数')

    record = ChargingRecord.query.get_or_404(int(record_id))
    
    # 普通用户只能看自己的记录，物业用户可以看所有记录
    if user_role != 'property' and record.user_id != current_user_id():
        return error('无权访问', 403, 403)
    
    # 如果指定了 limit，只返回最新的 N 条
    q = ChargingData.query.filter_by(record_id=record_id)
    if limit:
        # 先按时间戳降序，取最新的 limit 条，再按时间正序返回
        data_points = q.order_by(ChargingData.timestamp.desc()).limit(limit).all()
        data_points.reverse()  # 反转回时间正序
    else:
        data_points = q.order_by(ChargingData.timestamp.asc()).all()

    result = {
        'timestamps':  [],
        'voltage':     [],
        'current':     [],
        'temperature': []
    }
    for dp in data_points:
        from datetime import datetime, timezone
        t = datetime.fromtimestamp(dp.timestamp, tz=timezone.utc).astimezone().strftime('%H:%M:%S')
        result['timestamps'].append(t)
        result['voltage'].append(dp.voltage)
        result['current'].append(dp.current)
        result['temperature'].append(dp.battery_temp_ear)

    return success(result)


@charging_bp.get('/export')
@jwt_required()
def export_records():
    user_role  = current_user_role()
    device_id  = request.args.get('device_id')
    start_date = request.args.get('start_date')
    end_date   = request.args.get('end_date')

    # 物业用户导出全部记录，普通用户只能导出自己的记录
    if user_role == 'property':
        q = ChargingRecord.query
    else:
        user_id = current_user_id()
        q = ChargingRecord.query.filter_by(user_id=user_id)
    if device_id:
        dev = Device.query.filter_by(device_id=device_id).first()
        if dev:
            q = q.filter_by(device_id=dev.id)
    if start_date:
        q = q.filter(ChargingRecord.start_time >= start_date)
    if end_date:
        q = q.filter(ChargingRecord.start_time <= end_date + ' 23:59:59')

    records = q.order_by(ChargingRecord.start_time.desc()).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['开始时间', '结束时间', '时长(秒)', '电量(kWh)', '均功率(W)', '最高温(℃)', '预警次数'])
    for r in records:
        # 格式化时间字段
        start_str = r.start_time.strftime('%Y-%m-%d %H:%M:%S') if r.start_time else ''
        end_str = r.end_time.strftime('%Y-%m-%d %H:%M:%S') if r.end_time else ''
        writer.writerow([
            start_str, end_str, r.duration,
            r.energy_kwh, r.avg_power, r.max_temperature, r.alert_count
        ])

    resp = make_response(output.getvalue())
    resp.headers['Content-Type'] = 'text/csv; charset=utf-8-sig'
    resp.headers['Content-Disposition'] = 'attachment; filename=charging_records.csv'
    return resp
