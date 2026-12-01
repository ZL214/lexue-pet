from pathlib import Path

from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

# server/ 目录
APP_ROOT = Path(__file__).resolve().parents[2]


class EnvSettings(BaseSettings):
    """公共 Settings：统一读取 server/.env。"""

    model_config = SettingsConfigDict(
        env_file=(APP_ROOT / ".env",),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )


class AppSettings(EnvSettings):
    name: str = Field(alias="APP_NAME", default="乐学萌宠")
    environment: str = Field(alias="APP_ENV", default="dev")
    host: str = Field(alias="APP_HOST", default="127.0.0.1")
    port: int = Field(alias="APP_PORT", default=8000)
    debug: bool = Field(alias="APP_DEBUG", default=True)
    consent_version: str = Field(alias="CONSENT_VERSION", default="v1.0")
    demo_max_children: int = Field(alias="DEMO_MAX_CHILDREN", default=1)
    demo_parent_pin: str = Field(alias="DEMO_PARENT_PIN", default="1234")


class DatabaseSettings(EnvSettings):
    host: str = Field(alias="DB_HOST", default="127.0.0.1")
    port: int = Field(alias="DB_PORT", default=3306)
    name: str = Field(alias="DB_NAME", default="lexue_pet")
    user: str = Field(alias="DB_USER", default="lexue_pet")
    password: str = Field(alias="DB_PASSWORD", default="")
    echo: bool = Field(alias="DB_ECHO", default=False)
    pool_size: int = Field(alias="DB_POOL_SIZE", default=5)
    max_overflow: int = Field(alias="DB_MAX_OVERFLOW", default=10)
    pool_timeout: int = Field(alias="DB_POOL_TIMEOUT", default=30)
    pool_recycle: int = Field(alias="DB_POOL_RECYCLE", default=1800)

    @computed_field
    @property
    def url(self) -> str:
        return URL.create(
            "mysql+asyncmy",
            username=self.user,
            password=self.password,
            host=self.host,
            port=self.port,
            database=self.name,
            query={"charset": "utf8mb4"},
        ).render_as_string(hide_password=False)


class LLMSettings(EnvSettings):
    dashscope_api_key: str = Field(alias="DASHSCOPE_API_KEY", default="")
    dashscope_base_url: str = Field(
        alias="DASHSCOPE_BASE_URL",
        default="https://dashscope.aliyuncs.com/compatible-mode/v1",
    )
    text_provider: str = Field(alias="TEXT_PROVIDER", default="ollama")
    ollama_text_model: str = Field(
        alias="OLLAMA_TEXT_MODEL", default="qwen3:4b-instruct-2507-q4_K_M"
    )
    ollama_base_url: str = Field(
        alias="OLLAMA_BASE_URL", default="http://127.0.0.1:11434"
    )
    vlm_provider: str = Field(alias="VLM_PROVIDER", default="ollama")
    ollama_vlm_model: str = Field(
        alias="OLLAMA_VLM_MODEL", default="lexue-qwen3vl:4b"
    )
    text_model: str = Field(alias="TEXT_MODEL", default="qwen-plus")
    vlm_model: str = Field(alias="VLM_MODEL", default="qwen-vl-plus")
    asr_model: str = Field(alias="ASR_MODEL", default="qwen3-asr-flash")
    tts_provider: str = Field(alias="TTS_PROVIDER", default="edge")
    edge_tts_voice: str = Field(
        alias="EDGE_TTS_VOICE", default="zh-CN-XiaoxiaoNeural"
    )
    tts_model: str = Field(alias="TTS_MODEL", default="qwen3-tts-flash")


class EmbeddingSettings(EnvSettings):
    ollama_base_url: str = Field(alias="OLLAMA_BASE_URL", default="http://127.0.0.1:11434")
    model: str = Field(alias="EMBEDDING_MODEL", default="qwen3-embedding:0.6b")
    dimensions: int = Field(alias="EMBEDDING_DIMENSIONS", default=1024)


class RAGSettings(EnvSettings):
    milvus_uri: str = Field(alias="MILVUS_URI", default="http://127.0.0.1:19530")
    milvus_token: str = Field(alias="MILVUS_TOKEN", default="")
    milvus_db_name: str = Field(alias="MILVUS_DB_NAME", default="math_rag")
    collection_prefix: str = Field(alias="MILVUS_COLLECTION_PREFIX", default="lexue_pet_")


class AuthSettings(EnvSettings):
    jwt_secret: str = Field(alias="JWT_SECRET", default="dev-only-change-me")
    jwt_algorithm: str = Field(alias="JWT_ALGORITHM", default="HS256")
    student_token_days: int = Field(alias="STUDENT_TOKEN_DAYS", default=7)
    parent_mode_minutes: int = Field(alias="PARENT_MODE_MINUTES", default=30)
    admin_token_hours: int = Field(alias="ADMIN_TOKEN_HOURS", default=8)
    pin_max_failures: int = Field(alias="PIN_MAX_FAILURES", default=5)
    pin_lock_minutes: int = Field(alias="PIN_LOCK_MINUTES", default=15)


class WeChatSettings(EnvSettings):
    appid: str = Field(alias="WECHAT_APPID", default="")
    secret: str = Field(alias="WECHAT_SECRET", default="")
    auth_mock_enabled: bool = Field(alias="WECHAT_AUTH_MOCK_ENABLED", default=True)
    mock_openid: str = Field(alias="WECHAT_MOCK_OPENID", default="mock_openid_demo")


class StorageSettings(EnvSettings):
    root: str = Field(alias="STORAGE_ROOT", default="var/uploads")
    max_image_mb: int = Field(alias="MAX_IMAGE_MB", default=8)
    max_audio_mb: int = Field(alias="MAX_AUDIO_MB", default=2)

    @computed_field
    @property
    def root_path(self) -> Path:
        path = Path(self.root)
        return path if path.is_absolute() else APP_ROOT / path


class LoggingSettings(EnvSettings):
    level: str = Field(alias="LOGGING_LEVEL", default="INFO")


class Settings(BaseSettings):
    app: AppSettings = Field(default_factory=AppSettings)
    db: DatabaseSettings = Field(default_factory=DatabaseSettings)
    llm: LLMSettings = Field(default_factory=LLMSettings)
    embedding: EmbeddingSettings = Field(default_factory=EmbeddingSettings)
    rag: RAGSettings = Field(default_factory=RAGSettings)
    auth: AuthSettings = Field(default_factory=AuthSettings)
    wechat: WeChatSettings = Field(default_factory=WeChatSettings)
    storage: StorageSettings = Field(default_factory=StorageSettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)


settings = Settings()
