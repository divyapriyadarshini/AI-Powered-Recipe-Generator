import hashlib
import json
import time
from collections import OrderedDict

class RecipeCache:
    """Simple in-memory cache for recipe generation requests"""
    
    def __init__(self, max_size=100, ttl=3600):
        """
        Args:
            max_size: Maximum number of cached items
            ttl: Time to live in seconds (default 1 hour)
        """
        self.cache = OrderedDict()
        self.max_size = max_size
        self.ttl = ttl
        self.hits = 0
        self.misses = 0
    
    def _generate_key(self, ingredients, max_time='any', difficulty='any'):
        """Generate unique cache key from request parameters"""
        # Sort ingredients for consistent hashing
        sorted_ingredients = sorted(ingredients) if isinstance(ingredients, list) else sorted(ingredients.split(','))
        
        key_data = {
            'ingredients': sorted_ingredients,
            'max_time': max_time,
            'difficulty': difficulty
        }
        
        # Create hash
        key_string = json.dumps(key_data, sort_keys=True)
        return hashlib.md5(key_string.encode()).hexdigest()
    
    def get(self, ingredients, max_time='any', difficulty='any'):
        """Get cached recipe if available and not expired"""
        key = self._generate_key(ingredients, max_time, difficulty)
        
        if key in self.cache:
            cached_data, timestamp = self.cache[key]
            
            # Check if expired
            if time.time() - timestamp < self.ttl:
                # Move to end (most recently used)
                self.cache.move_to_end(key)
                self.hits += 1
                return cached_data
            else:
                # Expired, remove it
                del self.cache[key]
        
        self.misses += 1
        return None
    
    def set(self, ingredients, recipe_data, max_time='any', difficulty='any'):
        """Cache recipe generation result"""
        key = self._generate_key(ingredients, max_time, difficulty)
        
        # Remove oldest if cache is full
        if len(self.cache) >= self.max_size:
            self.cache.popitem(last=False)  # Remove oldest (FIFO)
        
        self.cache[key] = (recipe_data, time.time())
    
    def clear(self):
        """Clear all cached data"""
        self.cache.clear()
        self.hits = 0
        self.misses = 0
    
    def get_stats(self):
        """Get cache statistics"""
        total_requests = self.hits + self.misses
        hit_rate = (self.hits / total_requests * 100) if total_requests > 0 else 0
        
        return {
            'size': len(self.cache),
            'max_size': self.max_size,
            'hits': self.hits,
            'misses': self.misses,
            'hit_rate': f"{hit_rate:.2f}%",
            'total_requests': total_requests
        }
    
    def __len__(self):
        return len(self.cache)
    
    def __repr__(self):
        stats = self.get_stats()
        return f"RecipeCache(size={stats['size']}/{stats['max_size']}, hit_rate={stats['hit_rate']})"