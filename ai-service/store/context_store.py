"""
Redis-based context persistence for conversation history and user state.
Provides TTL-based storage with easy database migration interface.
"""
import json
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
import redis
from redis.exceptions import RedisError

from config import config

logger = logging.getLogger(__name__)

class ContextStore:
    """Redis-based context storage with TTL and fallback to in-memory."""
    
    def __init__(self):
        self.redis_client = None
        self.fallback_store = {}  # In-memory fallback
        self._initialize_redis()
    
    def _initialize_redis(self) -> None:
        """Initialize Redis connection with error handling."""
        try:
            self.redis_client = redis.from_url(
                config.database.redis_url,
                max_connections=config.database.redis_max_connections,
                decode_responses=True
            )
            # Test connection
            self.redis_client.ping()
            logger.info("Redis connection established successfully")
        except RedisError as e:
            logger.warning(f"Redis connection failed, using in-memory fallback: {e}")
            self.redis_client = None
        except Exception as e:
            logger.error(f"Unexpected error initializing Redis: {e}")
            self.redis_client = None
    
    def _get_key(self, prefix: str, user_id: str) -> str:
        """Generate Redis key with prefix and user ID."""
        return f"chatbot:{prefix}:{user_id}"
    
    def _serialize_data(self, data: Any) -> str:
        """Serialize data to JSON string."""
        if isinstance(data, datetime):
            return data.isoformat()
        return json.dumps(data, default=str)
    
    def _deserialize_data(self, data: str) -> Any:
        """Deserialize JSON string to Python object."""
        try:
            return json.loads(data)
        except json.JSONDecodeError:
            return data
    
    def _store_data(self, key: str, data: Any, ttl: Optional[int] = None) -> bool:
        """Store data in Redis or fallback store."""
        serialized_data = self._serialize_data(data)
        
        if self.redis_client:
            try:
                if ttl:
                    self.redis_client.setex(key, ttl, serialized_data)
                else:
                    self.redis_client.set(key, serialized_data)
                return True
            except RedisError as e:
                logger.error(f"Redis storage error: {e}")
                # Fall back to in-memory storage
                self.fallback_store[key] = {
                    'data': serialized_data,
                    'expires_at': datetime.now() + timedelta(seconds=ttl) if ttl else None
                }
                return True
        else:
            # Use in-memory storage
            self.fallback_store[key] = {
                'data': serialized_data,
                'expires_at': datetime.now() + timedelta(seconds=ttl) if ttl else None
            }
            return True
    
    def _retrieve_data(self, key: str) -> Optional[Any]:
        """Retrieve data from Redis or fallback store."""
        if self.redis_client:
            try:
                data = self.redis_client.get(key)
                return self._deserialize_data(data) if data else None
            except RedisError as e:
                logger.error(f"Redis retrieval error: {e}")
                # Fall back to in-memory storage
                return self._get_from_fallback(key)
        else:
            return self._get_from_fallback(key)
    
    def _get_from_fallback(self, key: str) -> Optional[Any]:
        """Retrieve data from fallback in-memory store."""
        if key not in self.fallback_store:
            return None
        
        entry = self.fallback_store[key]
        
        # Check if expired
        if entry['expires_at'] and datetime.now() > entry['expires_at']:
            del self.fallback_store[key]
            return None
        
        return self._deserialize_data(entry['data'])
    
    def store_conversation_context(self, user_id: str, context: Dict[str, Any]) -> bool:
        """Store conversation context for a user."""
        key = self._get_key('context', user_id)
        return self._store_data(key, context, config.database.redis_ttl)
    
    def get_conversation_context(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve conversation context for a user."""
        key = self._get_key('context', user_id)
        return self._retrieve_data(key)
    
    def update_conversation_context(self, user_id: str, updates: Dict[str, Any]) -> bool:
        """Update specific fields in conversation context."""
        context = self.get_conversation_context(user_id) or {}
        context.update(updates)
        return self.store_conversation_context(user_id, context)
    
    def store_session_data(self, session_id: str, data: Dict[str, Any]) -> bool:
        """Store session data."""
        key = self._get_key('session', session_id)
        return self._store_data(key, data, config.database.redis_ttl)
    
    def get_session_data(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve session data."""
        key = self._get_key('session', session_id)
        return self._retrieve_data(key)
    
    def store_mood_history(self, user_id: str, mood_entry: Dict[str, Any]) -> bool:
        """Store mood history entry for a user."""
        key = self._get_key('mood', user_id)
        
        # Get existing mood history
        mood_history = self.get_mood_history(user_id) or []
        mood_history.append(mood_entry)
        
        # Keep only last 100 entries
        if len(mood_history) > 100:
            mood_history = mood_history[-100:]
        
        return self._store_data(key, mood_history, config.database.redis_ttl)
    
    def get_mood_history(self, user_id: str, limit: int = 30) -> List[Dict[str, Any]]:
        """Retrieve mood history for a user."""
        key = self._get_key('mood', user_id)
        mood_history = self._retrieve_data(key) or []
        return mood_history[-limit:] if limit else mood_history
    
    def store_crisis_event(self, user_id: str, event_data: Dict[str, Any]) -> bool:
        """Store crisis event for audit purposes."""
        key = self._get_key('crisis', user_id)
        
        # Get existing crisis events
        crisis_events = self._retrieve_data(key) or []
        crisis_events.append({
            'timestamp': datetime.now().isoformat(),
            **event_data
        })
        
        # Keep only last 50 crisis events
        if len(crisis_events) > 50:
            crisis_events = crisis_events[-50:]
        
        return self._store_data(key, crisis_events, config.database.redis_ttl)
    
    def get_crisis_events(self, user_id: str) -> List[Dict[str, Any]]:
        """Retrieve crisis events for a user."""
        key = self._get_key('crisis', user_id)
        return self._retrieve_data(key) or []
    
    def delete_user_data(self, user_id: str) -> bool:
        """Delete all data for a user (GDPR compliance)."""
        try:
            keys_to_delete = [
                self._get_key('context', user_id),
                self._get_key('mood', user_id),
                self._get_key('crisis', user_id)
            ]
            
            if self.redis_client:
                for key in keys_to_delete:
                    try:
                        self.redis_client.delete(key)
                    except RedisError as e:
                        logger.error(f"Error deleting key {key}: {e}")
            else:
                for key in keys_to_delete:
                    self.fallback_store.pop(key, None)
            
            return True
        except Exception as e:
            logger.error(f"Error deleting user data for {user_id}: {e}")
            return False
    
    def health_check(self) -> Dict[str, Any]:
        """Check the health of the context store."""
        try:
            if self.redis_client:
                # Test Redis connection
                self.redis_client.ping()
                return {
                    'status': 'healthy',
                    'storage_type': 'redis',
                    'fallback_store_size': len(self.fallback_store)
                }
            else:
                return {
                    'status': 'healthy',
                    'storage_type': 'fallback',
                    'fallback_store_size': len(self.fallback_store)
                }
        except Exception as e:
            logger.error(f"Context store health check failed: {e}")
            return {
                'status': 'unhealthy',
                'error': str(e),
                'storage_type': 'fallback',
                'fallback_store_size': len(self.fallback_store)
            }

# Global context store instance
context_store = ContextStore()
