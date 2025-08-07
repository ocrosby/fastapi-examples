from fastapi import FastAPI, HTTPException, Depends, Query, BackgroundTasks
from pydantic import BaseModel, EmailStr
from typing import List, Optional, Dict, Any
import json
import hashlib
import time
from datetime import datetime, timedelta
import uvicorn
import asyncio
import aioredis
from cachetools import TTLCache, LRUCache
from functools import wraps

app = FastAPI(
    title="Caching Example",
    description="Demonstrating different caching strategies with FastAPI",
    version="1.0.0"
)

# Redis connection
try:
    redis_client = aioredis.from_url("redis://localhost:6379", decode_responses=True)
    redis_available = True
except:
    redis_available = False
    redis_client = None

# In-memory caches
ttl_cache = TTLCache(maxsize=100, ttl=300)  # 5 minutes TTL
lru_cache = LRUCache(maxsize=50)  # LRU cache with 50 items

# Pydantic models
class User(BaseModel):
    id: int
    username: str
    email: EmailStr
    role: str
    created_at: datetime

class Product(BaseModel):
    id: int
    name: str
    price: float
    category: str
    stock: int

class CacheInfo(BaseModel):
    key: str
    value: Any
    ttl: Optional[int]
    created_at: datetime
    accessed_at: Optional[datetime]

# Mock data
users_db = {
    1: {"id": 1, "username": "admin", "email": "admin@example.com", "role": "admin", "created_at": datetime.now()},
    2: {"id": 2, "username": "user1", "email": "user1@example.com", "role": "user", "created_at": datetime.now()},
    3: {"id": 3, "username": "premium", "email": "premium@example.com", "role": "premium", "created_at": datetime.now()},
}

products_db = {
    1: {"id": 1, "name": "Laptop", "price": 999.99, "category": "electronics", "stock": 10},
    2: {"id": 2, "name": "Mouse", "price": 29.99, "category": "electronics", "stock": 50},
    3: {"id": 3, "name": "Keyboard", "price": 149.99, "category": "electronics", "stock": 25},
    4: {"id": 4, "name": "T-Shirt", "price": 19.99, "category": "clothing", "stock": 100},
    5: {"id": 5, "name": "Book", "price": 9.99, "category": "books", "stock": 200},
}

# Cache utilities
def generate_cache_key(prefix: str, *args, **kwargs) -> str:
    """Generate a cache key from prefix and arguments"""
    key_parts = [prefix]
    
    # Add positional arguments
    for arg in args:
        key_parts.append(str(arg))
    
    # Add keyword arguments (sorted for consistency)
    for key, value in sorted(kwargs.items()):
        key_parts.append(f"{key}:{value}")
    
    return ":".join(key_parts)

def cache_decorator(ttl: int = 300, cache_type: str = "redis"):
    """Decorator for caching function results"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Generate cache key
            cache_key = generate_cache_key(func.__name__, *args, **kwargs)
            
            # Try to get from cache
            cached_value = await get_from_cache(cache_key, cache_type)
            if cached_value is not None:
                return cached_value
            
            # Execute function and cache result
            result = await func(*args, **kwargs)
            await set_cache(cache_key, result, ttl, cache_type)
            
            return result
        return wrapper
    return decorator

async def get_from_cache(key: str, cache_type: str = "redis") -> Optional[Any]:
    """Get value from cache"""
    try:
        if cache_type == "redis" and redis_available:
            value = await redis_client.get(key)
            if value:
                return json.loads(value)
        elif cache_type == "ttl":
            return ttl_cache.get(key)
        elif cache_type == "lru":
            return lru_cache.get(key)
    except Exception as e:
        print(f"Cache get error: {e}")
    return None

async def set_cache(key: str, value: Any, ttl: int = 300, cache_type: str = "redis"):
    """Set value in cache"""
    try:
        if cache_type == "redis" and redis_available:
            await redis_client.setex(key, ttl, json.dumps(value))
        elif cache_type == "ttl":
            ttl_cache[key] = value
        elif cache_type == "lru":
            lru_cache[key] = value
    except Exception as e:
        print(f"Cache set error: {e}")

async def invalidate_cache(pattern: str, cache_type: str = "redis"):
    """Invalidate cache entries matching pattern"""
    try:
        if cache_type == "redis" and redis_available:
            keys = await redis_client.keys(pattern)
            if keys:
                await redis_client.delete(*keys)
        elif cache_type == "ttl":
            keys_to_remove = [key for key in ttl_cache.keys() if pattern in key]
            for key in keys_to_remove:
                ttl_cache.pop(key, None)
        elif cache_type == "lru":
            keys_to_remove = [key for key in lru_cache.keys() if pattern in key]
            for key in keys_to_remove:
                lru_cache.pop(key, None)
    except Exception as e:
        print(f"Cache invalidation error: {e}")

async def get_cache_stats() -> Dict[str, Any]:
    """Get cache statistics"""
    stats = {
        "redis_available": redis_available,
        "ttl_cache_size": len(ttl_cache),
        "lru_cache_size": len(lru_cache),
    }
    
    if redis_available:
        try:
            redis_info = await redis_client.info()
            stats["redis_memory_usage"] = redis_info.get("used_memory_human", "N/A")
            stats["redis_keys"] = await redis_client.dbsize()
        except Exception as e:
            stats["redis_error"] = str(e)
    
    return stats

# Cached functions
@cache_decorator(ttl=300, cache_type="redis")
async def get_user_by_id(user_id: int) -> Optional[User]:
    """Get user by ID with caching"""
    await asyncio.sleep(0.1)  # Simulate database query
    user_data = users_db.get(user_id)
    if user_data:
        return User(**user_data)
    return None

@cache_decorator(ttl=600, cache_type="redis")
async def get_users_by_role(role: str) -> List[User]:
    """Get users by role with caching"""
    await asyncio.sleep(0.2)  # Simulate database query
    users = [User(**user_data) for user_data in users_db.values() if user_data["role"] == role]
    return users

@cache_decorator(ttl=180, cache_type="ttl")
async def get_product_by_id(product_id: int) -> Optional[Product]:
    """Get product by ID with TTL cache"""
    await asyncio.sleep(0.1)  # Simulate database query
    product_data = products_db.get(product_id)
    if product_data:
        return Product(**product_data)
    return None

@cache_decorator(ttl=3600, cache_type="lru")
async def get_products_by_category(category: str) -> List[Product]:
    """Get products by category with LRU cache"""
    await asyncio.sleep(0.3)  # Simulate database query
    products = [Product(**product_data) for product_data in products_db.values() if product_data["category"] == category]
    return products

@cache_decorator(ttl=60, cache_type="redis")
async def get_expensive_data(complexity: int) -> Dict[str, Any]:
    """Get expensive data with short cache duration"""
    await asyncio.sleep(complexity * 0.1)  # Simulate expensive computation
    return {
        "complexity": complexity,
        "result": f"Expensive computation result for complexity {complexity}",
        "timestamp": datetime.now().isoformat(),
        "cache_hit": False
    }

# Endpoints
@app.get("/users/{user_id}", response_model=User)
async def get_user(user_id: int):
    """Get user by ID with caching"""
    user = await get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

@app.get("/users/role/{role}", response_model=List[User])
async def get_users_by_role_endpoint(role: str):
    """Get users by role with caching"""
    users = await get_users_by_role(role)
    return users

@app.get("/products/{product_id}", response_model=Product)
async def get_product(product_id: int):
    """Get product by ID with TTL cache"""
    product = await get_product_by_id(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product

@app.get("/products/category/{category}", response_model=List[Product])
async def get_products_by_category_endpoint(category: str):
    """Get products by category with LRU cache"""
    products = await get_products_by_category(category)
    return products

@app.get("/expensive-data/{complexity}")
async def get_expensive_data_endpoint(complexity: int = Query(..., ge=1, le=10)):
    """Get expensive data with caching"""
    data = await get_expensive_data(complexity)
    return data

# Cache management endpoints
@app.post("/cache/invalidate/user/{user_id}")
async def invalidate_user_cache(user_id: int, background_tasks: BackgroundTasks):
    """Invalidate user-related cache entries"""
    patterns = [
        f"get_user_by_id:{user_id}",
        f"get_users_by_role:*"  # Invalidate role-based caches
    ]
    
    for pattern in patterns:
        background_tasks.add_task(invalidate_cache, pattern, "redis")
    
    return {"message": f"Cache invalidation scheduled for user {user_id}"}

@app.post("/cache/invalidate/product/{product_id}")
async def invalidate_product_cache(product_id: int, background_tasks: BackgroundTasks):
    """Invalidate product-related cache entries"""
    patterns = [
        f"get_product_by_id:{product_id}",
        f"get_products_by_category:*"  # Invalidate category-based caches
    ]
    
    for pattern in patterns:
        background_tasks.add_task(invalidate_cache, pattern, "ttl")
        background_tasks.add_task(invalidate_cache, pattern, "lru")
    
    return {"message": f"Cache invalidation scheduled for product {product_id}"}

@app.post("/cache/invalidate/pattern/{pattern}")
async def invalidate_cache_pattern(pattern: str, cache_type: str = Query("redis")):
    """Invalidate cache entries matching pattern"""
    await invalidate_cache(pattern, cache_type)
    return {"message": f"Cache invalidated for pattern '{pattern}' in {cache_type} cache"}

@app.get("/cache/stats")
async def get_cache_statistics():
    """Get cache statistics"""
    return await get_cache_stats()

@app.get("/cache/keys")
async def get_cache_keys(cache_type: str = Query("redis"), pattern: str = Query("*")):
    """Get cache keys (Redis only)"""
    if cache_type == "redis" and redis_available:
        try:
            keys = await redis_client.keys(pattern)
            return {"keys": keys, "count": len(keys)}
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Redis error: {e}")
    else:
        if cache_type == "ttl":
            keys = list(ttl_cache.keys())
        elif cache_type == "lru":
            keys = list(lru_cache.keys())
        else:
            keys = []
        
        # Filter by pattern (simple string matching)
        filtered_keys = [key for key in keys if pattern in key]
        return {"keys": filtered_keys, "count": len(filtered_keys)}

@app.delete("/cache/clear")
async def clear_cache(cache_type: str = Query("redis")):
    """Clear all cache entries"""
    if cache_type == "redis" and redis_available:
        await redis_client.flushdb()
    elif cache_type == "ttl":
        ttl_cache.clear()
    elif cache_type == "lru":
        lru_cache.clear()
    
    return {"message": f"Cache cleared for {cache_type}"}

# Cache warming endpoints
@app.post("/cache/warm/users")
async def warm_user_cache(background_tasks: BackgroundTasks):
    """Warm user cache by pre-loading common queries"""
    user_ids = list(users_db.keys())
    roles = list(set(user["role"] for user in users_db.values()))
    
    # Warm user cache
    for user_id in user_ids:
        background_tasks.add_task(get_user_by_id, user_id)
    
    # Warm role cache
    for role in roles:
        background_tasks.add_task(get_users_by_role, role)
    
    return {"message": f"Cache warming scheduled for {len(user_ids)} users and {len(roles)} roles"}

@app.post("/cache/warm/products")
async def warm_product_cache(background_tasks: BackgroundTasks):
    """Warm product cache by pre-loading common queries"""
    product_ids = list(products_db.keys())
    categories = list(set(product["category"] for product in products_db.values()))
    
    # Warm product cache
    for product_id in product_ids:
        background_tasks.add_task(get_product_by_id, product_id)
    
    # Warm category cache
    for category in categories:
        background_tasks.add_task(get_products_by_category, category)
    
    return {"message": f"Cache warming scheduled for {len(product_ids)} products and {len(categories)} categories"}

# Cache performance testing
@app.get("/cache/test/performance")
async def test_cache_performance():
    """Test cache performance with multiple requests"""
    results = []
    
    # Test without cache
    start_time = time.time()
    for i in range(5):
        await get_expensive_data(3)
    no_cache_time = time.time() - start_time
    
    # Test with cache (second run should be faster)
    start_time = time.time()
    for i in range(5):
        await get_expensive_data(3)
    cached_time = time.time() - start_time
    
    return {
        "no_cache_time": no_cache_time,
        "cached_time": cached_time,
        "improvement": (no_cache_time - cached_time) / no_cache_time * 100,
        "cache_hit_ratio": "Check cache stats for detailed information"
    }

# Cache monitoring
@app.get("/cache/monitor")
async def monitor_cache():
    """Monitor cache performance and health"""
    stats = await get_cache_stats()
    
    # Test cache health
    health_checks = {}
    
    # Test Redis
    if redis_available:
        try:
            await redis_client.ping()
            health_checks["redis"] = "healthy"
        except Exception as e:
            health_checks["redis"] = f"unhealthy: {e}"
    else:
        health_checks["redis"] = "unavailable"
    
    # Test in-memory caches
    try:
        ttl_cache["health_check"] = "ok"
        health_checks["ttl_cache"] = "healthy"
    except Exception as e:
        health_checks["ttl_cache"] = f"unhealthy: {e}"
    
    try:
        lru_cache["health_check"] = "ok"
        health_checks["lru_cache"] = "healthy"
    except Exception as e:
        health_checks["lru_cache"] = f"unhealthy: {e}"
    
    return {
        "timestamp": datetime.now().isoformat(),
        "stats": stats,
        "health": health_checks
    }

# Health check
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "caching": "enabled",
        "redis_available": redis_available,
        "timestamp": datetime.now().isoformat()
    }

# Startup and shutdown events
@app.on_event("startup")
async def startup_event():
    """Initialize cache on startup"""
    print("Initializing cache...")
    if redis_available:
        try:
            await redis_client.ping()
            print("Redis cache connected")
        except Exception as e:
            print(f"Redis connection failed: {e}")

@app.on_event("shutdown")
async def shutdown_event():
    """Clean up cache on shutdown"""
    print("Cleaning up cache...")
    if redis_available:
        await redis_client.close()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
