"""Centralized configuration management using Pydantic Settings."""
from typing import List, Optional
from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # AWS Configuration
    aws_region: str = Field(default="us-east-1", description="AWS region")
    aws_s3_bucket_name: str = Field(..., description="S3 bucket for ArcticDB")
    aws_access_key_id: Optional[str] = Field(default=None, description="AWS access key")
    aws_secret_access_key: Optional[str] = Field(default=None, description="AWS secret key")
    
    # Redis Configuration
    redis_url: str = Field(default="redis://localhost:6379", description="Redis connection URL")
    
    # Secrets Manager
    use_secrets_manager: bool = Field(default=False, description="Use AWS Secrets Manager")
    hyperliquid_private_key_secret: str = Field(
        default="oracle/hyperliquid/private-key",
        description="Secret name for Hyperliquid private key"
    )
    seda_api_key_secret: str = Field(
        default="oracle/seda/api-key",
        description="Secret name for SEDA API key"
    )
    
    # Direct secrets (dev only)
    hyperliquid_private_key: Optional[str] = Field(default=None, description="Hyperliquid private key")
    seda_api_key: Optional[str] = Field(default=None, description="SEDA API key")
    
    # API Configuration
    api_key: str = Field(..., description="API key for authentication")
    admin_token: str = Field(..., description="Admin token for privileged endpoints")
    rate_limit_per_minute: int = Field(default=100, description="Rate limit per API key")
    cors_origins: str = Field(
        default="http://localhost:3000",
        description="Comma-separated list of allowed CORS origins"
    )
    
    # SQS Configuration
    sqs_queue_url: Optional[str] = Field(default=None, description="SQS queue URL for jobs")
    sqs_dlq_url: Optional[str] = Field(default=None, description="SQS DLQ URL")
    
    # Worker Configuration
    consumer_count: int = Field(default=5, description="Number of SQS consumers")
    scheduler_interval: int = Field(default=60, description="Scheduler interval in seconds")
    
    # Logging
    log_level: str = Field(default="INFO", description="Logging level")
    log_format: str = Field(default="json", description="Log format: json or text")
    
    # Hyperliquid Configuration
    hyperliquid_base_url: str = Field(
        default="https://api.hyperliquid-testnet.xyz",
        description="Hyperliquid API base URL"
    )
    hyperliquid_dex: str = Field(default="gpu", description="DEX identifier")
    hyperliquid_push_interval: int = Field(default=3, description="Push interval in seconds")
    
    # Oracle Configuration
    default_gpu: str = Field(default="H100", description="Default GPU type")
    aggregation_method: str = Field(default="exp5", description="Aggregation method")
    staleness_threshold: int = Field(default=3600, description="Staleness threshold in seconds")
    dead_threshold: int = Field(default=7200, description="Dead threshold in seconds")
    
    # Development
    debug: bool = Field(default=False, description="Debug mode")
    enable_docs: bool = Field(default=True, description="Enable API documentation")
    
    @property
    def cors_origins_list(self) -> List[str]:
        """Parse CORS origins from comma-separated string."""
        return [origin.strip() for origin in self.cors_origins.split(",")]
    
    @property
    def is_production(self) -> bool:
        """Check if running in production mode."""
        return not self.debug and self.use_secrets_manager


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()

