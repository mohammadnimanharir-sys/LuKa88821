"""
应用配置
"""
import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


class BaseConfig:
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'jwt-secret')
    JWT_ACCESS_TOKEN_EXPIRES  = timedelta(seconds=int(os.getenv('JWT_ACCESS_TOKEN_EXPIRES', 3600)))
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(seconds=int(os.getenv('JWT_REFRESH_TOKEN_EXPIRES', 2592000)))
    REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
    DEVICE_OFFLINE_TIMEOUT_SECONDS = int(os.getenv('DEVICE_OFFLINE_TIMEOUT_SECONDS', 45))

    # 华为云 IoT —— 应用侧接入（AK/SK）
    HUAWEI_IOT_HOST          = os.getenv('HUAWEI_IOT_HOST', '')
    HUAWEI_IOT_PORT          = int(os.getenv('HUAWEI_IOT_PORT', 8883))
    HUAWEI_IOT_ACCESS_KEY    = os.getenv('HUAWEI_IOT_ACCESS_KEY', '')
    HUAWEI_IOT_ACCESS_SECRET = os.getenv('HUAWEI_IOT_ACCESS_SECRET', '')
    HUAWEI_IOT_PROJECT_ID    = os.getenv('HUAWEI_IOT_PROJECT_ID', '')
    HUAWEI_IAM_PROJECT       = os.getenv('HUAWEI_IAM_PROJECT', 'cn-south-1')

    # 华为云 IoTDA AMQP 1.0 接入（接收设备数据）
    HUAWEI_IOT_AMQP_HOST        = os.getenv('HUAWEI_IOT_AMQP_HOST', '')
    HUAWEI_IOT_AMQP_PORT        = int(os.getenv('HUAWEI_IOT_AMQP_PORT', 5671))
    HUAWEI_IOT_AMQP_QUEUE       = os.getenv('HUAWEI_IOT_AMQP_QUEUE', 'DefaultQueue')
    HUAWEI_IOT_AMQP_ACCESS_KEY  = os.getenv('HUAWEI_IOT_AMQP_ACCESS_KEY', '')
    HUAWEI_IOT_AMQP_ACCESS_CODE = os.getenv('HUAWEI_IOT_AMQP_ACCESS_CODE', '')

    # 微信
    WECHAT_APP_ID      = os.getenv('WECHAT_APP_ID', '')
    WECHAT_APP_SECRET  = os.getenv('WECHAT_APP_SECRET', '')
    WECHAT_TEMPLATE_ID = os.getenv('WECHAT_TEMPLATE_ID', '')

    # 阿里云短信
    ALIYUN_ACCESS_KEY    = os.getenv('ALIYUN_ACCESS_KEY', '')
    ALIYUN_ACCESS_SECRET = os.getenv('ALIYUN_ACCESS_SECRET', '')
    ALIYUN_SMS_SIGN      = os.getenv('ALIYUN_SMS_SIGN', '')
    ALIYUN_SMS_TEMPLATE  = os.getenv('ALIYUN_SMS_TEMPLATE', '')

    # 物业管理员注册密钥（调用 /auth/register-property 时需要）
    ADMIN_SECRET_KEY = os.getenv('ADMIN_SECRET_KEY', '')


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'mysql+pymysql://root:password@localhost:3306/charging_db')


class ProductionConfig(BaseConfig):
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL')


config_by_name = {
    'development': DevelopmentConfig,
    'production':  ProductionConfig
}
