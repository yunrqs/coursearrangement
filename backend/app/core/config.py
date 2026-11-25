"""应用配置：从环境变量 / .env 读取。"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "智能校园课程排课与调度系统"
    database_url: str = "mysql+pymysql://root:123456@127.0.0.1:3306/scheduling"

    # 模拟退火默认参数
    sa_initial_temp: float = 1000.0
    sa_cooling_rate: float = 0.98
    sa_max_iterations: int = 5000

    # 认证（生产环境务必通过环境变量覆盖为随机强密钥）
    secret_key: str = "dev-only-secret-key-0123456789-abcdefghijklmnop"
    access_token_expire_minutes: int = 720


settings = Settings()