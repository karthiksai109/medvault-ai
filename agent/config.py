"""MedVault AI — Configuration"""
import os
from pydantic import BaseModel, Field


class AkashMLConfig(BaseModel):
    api_key: str = Field(default_factory=lambda: os.getenv("AKASHML_API_KEY", ""))
    base_url: str = Field(default_factory=lambda: os.getenv("AKASHML_BASE_URL", "https://api.akashml.com/v1"))
    model: str = Field(default_factory=lambda: os.getenv("AKASHML_MODEL", "deepseek-ai/DeepSeek-V3.1"))


class VeniceConfig(BaseModel):
    api_key: str = Field(default_factory=lambda: os.getenv("VENICE_API_KEY", ""))
    base_url: str = Field(default_factory=lambda: os.getenv("VENICE_BASE_URL", "https://api.venice.ai/api/v1"))
    chat_model: str = Field(default_factory=lambda: os.getenv("VENICE_CHAT_MODEL", "venice-uncensored"))
    vision_model: str = Field(default_factory=lambda: os.getenv("VENICE_VISION_MODEL", "qwen3-vl-235b-a22b"))
    image_model: str = Field(default_factory=lambda: os.getenv("VENICE_IMAGE_MODEL", "fluently-xl"))
    audio_model: str = Field(default_factory=lambda: os.getenv("VENICE_AUDIO_MODEL", "tts-kokoro"))
    embedding_model: str = Field(default_factory=lambda: os.getenv("VENICE_EMBEDDING_MODEL", "text-embedding-ada-002"))


class AgentConfig(BaseModel):
    name: str = Field(default_factory=lambda: os.getenv("AGENT_NAME", "medvault-ai"))
    log_level: str = Field(default_factory=lambda: os.getenv("AGENT_LOG_LEVEL", "INFO"))
    health_port: int = Field(default_factory=lambda: int(os.getenv("AGENT_HEALTH_PORT", "8080")))
    state_dir: str = Field(default_factory=lambda: os.getenv("AGENT_STATE_DIR", "./state"))
    demo_mode: bool = Field(default_factory=lambda: os.getenv("DEMO_MODE", "true").lower() == "true")
    akashml: AkashMLConfig = Field(default_factory=AkashMLConfig)
    venice: VeniceConfig = Field(default_factory=VeniceConfig)
