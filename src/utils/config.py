"""
Configuration management module for the stress-test-suite framework.

This module provides the Configuration class for managing application
settings and environment-specific configurations.
"""

import os
import logging
from typing import Dict, Any, Optional, Union
from pathlib import Path
import yaml
import json
from pydantic import BaseSettings, Field, validator

logger = logging.getLogger(__name__)


class DatabaseSettings(BaseSettings):
    """Database configuration settings."""
    
    url: str = Field(default="sqlite:///./stress_test_suite.db", env="DATABASE_URL")
    pool_size: int = Field(default=10, env="DATABASE_POOL_SIZE")
    max_overflow: int = Field(default=20, env="DATABASE_MAX_OVERFLOW")
    
    class Config:
        env_prefix = "DATABASE_"


class APISettings(BaseSettings):
    """API server configuration settings."""
    
    host: str = Field(default="0.0.0.0", env="API_HOST")
    port: int = Field(default=8000, env="API_PORT")
    workers: int = Field(default=1, env="API_WORKERS")
    reload: bool = Field(default=False, env="API_RELOAD")
    debug: bool = Field(default=False, env="API_DEBUG")
    
    class Config:
        env_prefix = "API_"


class LoggingSettings(BaseSettings):
    """Logging configuration settings."""
    
    level: str = Field(default="INFO", env="LOG_LEVEL")
    format: str = Field(default="%(asctime)s - %(name)s - %(levelname)s - %(message)s", env="LOG_FORMAT")
    file_path: Optional[str] = Field(default=None, env="LOG_FILE_PATH")
    max_file_size: int = Field(default=10485760, env="LOG_MAX_FILE_SIZE")  # 10MB
    backup_count: int = Field(default=5, env="LOG_BACKUP_COUNT")
    
    @validator("level")
    def validate_log_level(cls, v):
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in valid_levels:
            raise ValueError(f"Log level must be one of {valid_levels}")
        return v.upper()
    
    class Config:
        env_prefix = "LOG_"


class MetricsSettings(BaseSettings):
    """Metrics collection configuration settings."""
    
    enabled: bool = Field(default=True, env="METRICS_ENABLED")
    port: int = Field(default=9090, env="METRICS_PORT")
    path: str = Field(default="/metrics", env="METRICS_PATH")
    collection_interval: int = Field(default=60, env="METRICS_COLLECTION_INTERVAL")
    
    class Config:
        env_prefix = "METRICS_"


class SecuritySettings(BaseSettings):
    """Security configuration settings."""
    
    secret_key: str = Field(default="change-me-in-production", env="SECRET_KEY")
    algorithm: str = Field(default="HS256", env="JWT_ALGORITHM")
    access_token_expire_minutes: int = Field(default=30, env="ACCESS_TOKEN_EXPIRE_MINUTES")
    allowed_hosts: list = Field(default=["*"], env="ALLOWED_HOSTS")
    
    class Config:
        env_prefix = "SECURITY_"


class Configuration:
    """
    Main configuration class for the stress-test-suite framework.
    
    This class handles loading configuration from various sources and provides
    access to configuration settings throughout the application.
    """
    
    def __init__(self, config_data: Optional[Dict[str, Any]] = None):
        """Initialize configuration with optional configuration data.
        
        Args:
            config_data: Optional configuration dictionary
        """
        self._config_data = config_data or {}
        self._database_settings = None
        self._api_settings = None
        self._logging_settings = None
        self._metrics_settings = None
        self._security_settings = None
        
        # Load configuration
        self._load_configuration()
    
    def _load_configuration(self):
        """Load configuration from various sources."""
        # Priority order:
        # 1. Environment variables
        # 2. Configuration file
        # 3. Default values
        
        # Load from configuration file if specified
        config_file = os.getenv("CONFIG_FILE")
        if config_file and os.path.exists(config_file):
            self._load_from_file(config_file)
        
        # Load from environment variables
        self._load_from_environment()
        
        # Initialize settings objects
        self._database_settings = DatabaseSettings()
        self._api_settings = APISettings()
        self._logging_settings = LoggingSettings()
        self._metrics_settings = MetricsSettings()
        self._security_settings = SecuritySettings()
    
    def _load_from_file(self, config_file: str):
        """Load configuration from a file.
        
        Args:
            config_file: Path to configuration file
        """
        try:
            config_path = Path(config_file)
            
            with open(config_path, 'r') as f:
                if config_path.suffix.lower() in ['.yaml', '.yml']:
                    file_config = yaml.safe_load(f)
                elif config_path.suffix.lower() == '.json':
                    file_config = json.load(f)
                else:
                    logger.warning(f"Unsupported config file format: {config_path.suffix}")
                    return
                
                # Merge with existing configuration
                self._merge_config(self._config_data, file_config)
                
        except Exception as e:
            logger.error(f"Error loading configuration from {config_file}: {e}")
    
    def _load_from_environment(self):
        """Load configuration from environment variables."""
        # Environment variables are handled by Pydantic settings classes
        pass
    
    def _merge_config(self, base: Dict[str, Any], update: Dict[str, Any]):
        """Recursively merge configuration dictionaries.
        
        Args:
            base: Base configuration dictionary
            update: Update configuration dictionary
        """
        for key, value in update.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._merge_config(base[key], value)
            else:
                base[key] = value
    
    @property
    def database(self) -> DatabaseSettings:
        """Get database configuration settings."""
        return self._database_settings
    
    @property
    def api(self) -> APISettings:
        """Get API configuration settings."""
        return self._api_settings
    
    @property
    def logging(self) -> LoggingSettings:
        """Get logging configuration settings."""
        return self._logging_settings
    
    @property
    def metrics(self) -> MetricsSettings:
        """Get metrics configuration settings."""
        return self._metrics_settings
    
    @property
    def security(self) -> SecuritySettings:
        """Get security configuration settings."""
        return self._security_settings
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value by key.
        
        Args:
            key: Configuration key (supports dot notation)
            default: Default value if key not found
            
        Returns:
            Configuration value or default
        """
        keys = key.split('.')
        value = self._config_data
        
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default
    
    def set(self, key: str, value: Any):
        """Set a configuration value by key.
        
        Args:
            key: Configuration key (supports dot notation)
            value: Value to set
        """
        keys = key.split('.')
        config = self._config_data
        
        # Navigate to the parent of the target key
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        # Set the value
        config[keys[-1]] = value
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to a dictionary.
        
        Returns:
            Configuration dictionary
        """
        return {
            "database": self.database.dict(),
            "api": self.api.dict(),
            "logging": self.logging.dict(),
            "metrics": self.metrics.dict(),
            "security": self.security.dict(),
            "custom": self._config_data
        }
    
    def save_to_file(self, file_path: str):
        """Save configuration to a file.
        
        Args:
            file_path: Path to save configuration file
        """
        try:
            config_path = Path(file_path)
            config_dict = self.to_dict()
            
            with open(config_path, 'w') as f:
                if config_path.suffix.lower() in ['.yaml', '.yml']:
                    yaml.dump(config_dict, f, default_flow_style=False)
                elif config_path.suffix.lower() == '.json':
                    json.dump(config_dict, f, indent=2)
                else:
                    raise ValueError(f"Unsupported config file format: {config_path.suffix}")
                    
        except Exception as e:
            logger.error(f"Error saving configuration to {file_path}: {e}")
            raise