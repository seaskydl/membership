import json
from pathlib import Path
from typing import Union, Literal
from decimal  import Decimal
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# 项目根目录路径
BASE_DIR = Path.cwd() #Path(__file__).resolve().parent.parent

# 定义允许的整数 Key 类型
RoleKey = Literal[1, 2, 3] #MemberRole

class Settings(BaseSettings):
    # --- 基础配置 ---
    APP_NAME: str = "My App Name"
    APP_VER: str = "0.0"
    APP_AUTH: str = "Jason"

    PROJECT_NAME: str = "My FastAPI Application"
    ENV: str = Field(default="development", description="ENV: development / production")
    DEBUG: bool = True

    # --- 服务配置 ---
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    WORKERS: int = 1

    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",  # Example: your React or Angular frontend running on localhost:3000
        "http://127.0.0.1:3000",
        #"http://192.168.8.109:3000",
        "*" # Allow all origins (not recommended for production)
    ]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: Union[str, list[str]]) -> list[str]:
        # 如果从环境变量读取到了字符串，优先尝试 JSON 解析；若失败则按逗号分隔处理
        if isinstance(v, str):
            v_stripped = v.strip()
            if v_stripped.startswith("[") and v_stripped.endswith("]"):
                try:
                    return json.loads(v_stripped)
                except json.JSONDecodeError:
                    pass
            return [item.strip() for item in v_stripped.split(",") if item.strip()]
        return v

    # --- 数据库配置 ---
    # 支持从 .env 自动读取，若未配置则使用默认值
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_USER: str = "postgres"
    DB_PASSWORD: str = "secret"
    DB_NAME: str = "my_database"

    DEFAULT_CACHE_TTL: int = 300

    @property
    def DATABASE_URL(self) -> str:
        """动态拼接数据库连接串"""
        return f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    # --- JWT / 安全配置 ---
    JWT_SECRET_KEY: str = "your-default-super-secret-key-change-it-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24小时

    # --- APPLIATION  SETTINGS
    MONTHLY_PERSONAL_SALES: int = 0
    TOTAL_ACTIVE_DIRECT_LFET: int = 1
    TOTAL_ACTIVE_DIRECT_RIGHT: int = 1

    DEFAULT_RATES: dict[int, Decimal] = {
        1: Decimal("1.00"),
        2: Decimal("0.80"),
        3: Decimal("0.60"),
    }

    # --- 读取 .env 文件配置 ---
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=True,   # 区分大小写
        extra="ignore"          # 忽略未定义的额外环境变量
    )

# 实例化全局单例对象
settings = Settings()