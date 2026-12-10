from pydantic_settings import BaseSettings
from typing import List
from pathlib import Path
import json

class Settings(BaseSettings):
    # 数据库配置
    DB_HOST: str = "localhost"
    DB_PORT: int = 3306
    DB_USER: str = "root"
    DB_PASSWORD: str = "123456"
    DB_NAME: str = "self_system"

    # API配置
    API_PREFIX: str = "/api/todo"
    CORS_ORIGINS: str = '["http://localhost:3000"]'

    # 文件上传配置
    UPLOAD_DIR: str = "./uploads"
    MAX_FILE_SIZE: int = 10485760  # 10MB

    # 知识库目录：支持绝对路径，或相对 backend 目录的路径
    NOTEBOOKS_DIR: str = "../../.notebooks"

    @property
    def notebooks_path(self) -> Path:
        p = Path(self.NOTEBOOKS_DIR)
        if not p.is_absolute():
            p = Path(__file__).resolve().parent / p
        return p.resolve()

    @property
    def DATABASE_URL(self) -> str:
        # 显式指定 utf8mb4：否则 PyMySQL 在 MySQL 8 上按服务端默认字符集连接，
        # 中文会被写成/读成 '?'（本地 MySQL 5.7 恰好兼容，线上 8.0 才暴露）。
        return (f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}"
                f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset=utf8mb4")

    @property
    def cors_origins_list(self) -> List[str]:
        try:
            return json.loads(self.CORS_ORIGINS)
        except:
            return ["http://localhost:3000"]

    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()