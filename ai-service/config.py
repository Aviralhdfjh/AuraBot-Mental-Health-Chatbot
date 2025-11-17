"""
Configuration settings for the Mental Health Chatbot API.
Uses environment variables with sensible defaults for development.
"""
import os
from typing import List, Dict, Any
from dataclasses import dataclass
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

@dataclass
class DatabaseConfig:
    """Database configuration settings."""
    redis_url: str = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
    redis_ttl: int = int(os.getenv('REDIS_TTL', '2592000'))  # 30 days in seconds
    redis_max_connections: int = int(os.getenv('REDIS_MAX_CONNECTIONS', '10'))

@dataclass
class SecurityConfig:
    """Security and authentication settings."""
    secret_key: str = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    jwt_secret: str = os.getenv('JWT_SECRET', 'jwt-secret-change-in-production')
    api_key: str = os.getenv('API_KEY', 'dev-api-key')
    require_https: bool = os.getenv('REQUIRE_HTTPS', 'false').lower() == 'true'
    rate_limit_per_minute: int = int(os.getenv('RATE_LIMIT_PER_MINUTE', '60'))

@dataclass
class LoggingConfig:
    """Logging configuration settings."""
    log_level: str = os.getenv('LOG_LEVEL', 'INFO')
    log_format: str = os.getenv('LOG_FORMAT', 'json')  # json or text
    log_file: str = os.getenv('LOG_FILE', 'logs/chatbot.log')
    audit_log_file: str = os.getenv('AUDIT_LOG_FILE', 'logs/crisis_audit.log')

@dataclass
class CrisisConfig:
    """Crisis intervention configuration."""
    safety_threshold: float = float(os.getenv('SAFETY_THRESHOLD', '0.8'))
    escalation_enabled: bool = os.getenv('ESCALATION_ENABLED', 'true').lower() == 'true'
    audit_crisis_events: bool = os.getenv('AUDIT_CRISIS_EVENTS', 'true').lower() == 'true'

@dataclass
class ServerConfig:
    """Server configuration settings."""
    host: str = os.getenv('HOST', '0.0.0.0')
    port: int = int(os.getenv('PORT', '5000'))
    debug: bool = os.getenv('DEBUG', 'false').lower() == 'true'
    workers: int = int(os.getenv('WORKERS', '4'))

class Config:
    """Main configuration class."""
    
    def __init__(self):
        self.database = DatabaseConfig()
        self.security = SecurityConfig()
        self.logging = LoggingConfig()
        self.crisis = CrisisConfig()
        self.server = ServerConfig()
        
        # Crisis resources loaded from environment or defaults
        self.crisis_resources = self._load_crisis_resources()
        
        # NLP model settings
        self.max_context_emotions = int(os.getenv('MAX_CONTEXT_EMOTIONS', '20'))
        self.sentiment_cache_ttl = int(os.getenv('SENTIMENT_CACHE_TTL', '3600'))  # 1 hour
    
    def _load_crisis_resources(self) -> List[Dict[str, Any]]:
        """Load crisis resources from environment or use defaults."""
        resources_env = os.getenv('CRISIS_RESOURCES')
        if resources_env:
            try:
                import json
                return json.loads(resources_env)
            except json.JSONDecodeError:
                pass
        
        # Default crisis resources
        return [
            {
                "name": "National Suicide Prevention Helpline",
                "number": "111",
                "description": "24/7 crisis support in India",
                "locale": "india",
                "priority": 1
            },
            {
                "name": "State Mansik Swasthya Helpline",
                "number": "104",
                "description": "Uttar Pradesh mental health support",
                "locale": "uttar_pradesh",
                "priority": 2
            },
            {
                "name": "KIRAN Mental Health Helpline",
                "number": "1800-599-0019",
                "description": "National mental health rehabilitation helpline",
                "locale": "india",
                "priority": 3
            },
            {
                "name": "Vandrevala Foundation",
                "number": "9999666555",
                "description": "24/7 mental health support",
                "locale": "india",
                "priority": 4
            }
        ]
    
    def get_crisis_resources_by_locale(self, locale: str = 'india') -> List[Dict[str, Any]]:
        """Get crisis resources filtered by locale."""
        return [r for r in self.crisis_resources if r.get('locale') == locale]
    
    def get_primary_crisis_resource(self, locale: str = 'india') -> Dict[str, Any]:
        """Get the primary crisis resource for a locale."""
        resources = self.get_crisis_resources_by_locale(locale)
        return next((r for r in resources if r.get('priority') == 1), resources[0] if resources else {})

# Global config instance
config = Config()
