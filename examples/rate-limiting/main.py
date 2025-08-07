from fastapi import FastAPI, HTTPException, Depends, Request, Response
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr
from typing import Dict, Optional, List
import time
import hashlib
import json
from datetime import datetime, timedelta
import uvicorn
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import redis
import asyncio

# Initialize rate limiter
limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title="Rate Limiting Example",
    description="Demonstrating different rate limiting strategies",
    version="1.0.0"
)

# Add rate limiter to app
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Redis connection (optional, for distributed rate limiting)
try:
    redis_client = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)
    redis_available = True
except:
    redis_available = False
    redis_client = None

# In-memory storage for rate limiting (use Redis in production)
rate_limit_store: Dict[str, Dict] = {}

# Security
security = HTTPBearer()

# Pydantic models
class User(BaseModel):
    id: int
    username: str
    email: EmailStr
    role: str

class LoginRequest(BaseModel):
    username: str
    password: str

class APIKeyRequest(BaseModel):
    name: str
    description: Optional[str] = None

class RateLimitInfo(BaseModel):
    limit: int
    remaining: int
    reset_time: datetime
    window: int

# Mock user database
users_db = {
    "admin": {"id": 1, "username": "admin", "email": "admin@example.com", "role": "admin"},
    "user1": {"id": 2, "username": "user1", "email": "user1@example.com", "role": "user"},
    "premium": {"id": 3, "username": "premium", "email": "premium@example.com", "role": "premium"},
}

# Mock API keys
api_keys = {
    "key_123": {"user_id": 1, "name": "Admin Key", "permissions": ["read", "write", "admin"]},
    "key_456": {"user_id": 2, "name": "User Key", "permissions": ["read"]},
    "key_789": {"user_id": 3, "name": "Premium Key", "permissions": ["read", "write"]},
}

# Utility functions
def get_user_from_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> User:
    """Get user from JWT token (simplified)"""
    # In a real app, you'd decode and validate the JWT token
    token = credentials.credentials
    
    # Simple token validation (replace with proper JWT validation)
    if token == "admin_token":
        user_data = users_db["admin"]
    elif token == "user_token":
        user_data = users_db["user1"]
    elif token == "premium_token":
        user_data = users_db["premium"]
    else:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    return User(**user_data)

def get_user_from_api_key(api_key: str) -> Optional[Dict]:
    """Get user from API key"""
    return api_keys.get(api_key)

def get_rate_limit_key(request: Request, user_id: Optional[int] = None) -> str:
    """Generate rate limit key based on IP and user"""
    ip = get_remote_address(request)
    if user_id:
        return f"user:{user_id}:{ip}"
    return f"ip:{ip}"

def check_rate_limit(key: str, limit: int, window: int) -> Dict:
    """Check rate limit for a key"""
    now = time.time()
    window_start = now - window
    
    if redis_available:
        # Use Redis for distributed rate limiting
        current_count = redis_client.zcount(key, window_start, now)
        if current_count >= limit:
            return {"allowed": False, "remaining": 0, "reset_time": now + window}
        
        # Add current request
        redis_client.zadd(key, {str(now): now})
        redis_client.expire(key, window)
        
        return {"allowed": True, "remaining": limit - current_count - 1, "reset_time": now + window}
    else:
        # Use in-memory storage
        if key not in rate_limit_store:
            rate_limit_store[key] = {"requests": [], "limit": limit, "window": window}
        
        store = rate_limit_store[key]
        # Remove old requests
        store["requests"] = [req_time for req_time in store["requests"] if req_time > window_start]
        
        if len(store["requests"]) >= limit:
            return {"allowed": False, "remaining": 0, "reset_time": now + window}
        
        # Add current request
        store["requests"].append(now)
        
        return {"allowed": True, "remaining": limit - len(store["requests"]), "reset_time": now + window}

def rate_limit_middleware(request: Request, call_next):
    """Custom rate limiting middleware"""
    # Get rate limit info
    ip = get_remote_address(request)
    key = f"ip:{ip}"
    
    # Apply rate limit (10 requests per minute)
    rate_limit = check_rate_limit(key, 10, 60)
    
    if not rate_limit["allowed"]:
        raise HTTPException(
            status_code=429,
            detail={
                "error": "Rate limit exceeded",
                "reset_time": datetime.fromtimestamp(rate_limit["reset_time"]).isoformat(),
                "limit": 10,
                "window": 60
            }
        )
    
    # Add rate limit headers
    response = call_next(request)
    response.headers["X-RateLimit-Limit"] = "10"
    response.headers["X-RateLimit-Remaining"] = str(rate_limit["remaining"])
    response.headers["X-RateLimit-Reset"] = str(int(rate_limit["reset_time"]))
    
    return response

# Rate limiting decorators
def user_rate_limit(limit: int, window: int):
    """Decorator for user-based rate limiting"""
    def decorator(func):
        async def wrapper(*args, request: Request, user: User = Depends(get_user_from_token), **kwargs):
            key = get_rate_limit_key(request, user.id)
            rate_limit = check_rate_limit(key, limit, window)
            
            if not rate_limit["allowed"]:
                raise HTTPException(
                    status_code=429,
                    detail={
                        "error": "User rate limit exceeded",
                        "reset_time": datetime.fromtimestamp(rate_limit["reset_time"]).isoformat(),
                        "limit": limit,
                        "window": window
                    }
                )
            
            return await func(*args, request=request, user=user, **kwargs)
        return wrapper
    return decorator

def api_key_rate_limit(limit: int, window: int):
    """Decorator for API key-based rate limiting"""
    def decorator(func):
        async def wrapper(*args, request: Request, api_key: str = Depends(security), **kwargs):
            # Extract API key from Authorization header
            if api_key.credentials not in api_keys:
                raise HTTPException(status_code=401, detail="Invalid API key")
            
            user_info = api_keys[api_key.credentials]
            key = f"api_key:{api_key.credentials}"
            rate_limit = check_rate_limit(key, limit, window)
            
            if not rate_limit["allowed"]:
                raise HTTPException(
                    status_code=429,
                    detail={
                        "error": "API key rate limit exceeded",
                        "reset_time": datetime.fromtimestamp(rate_limit["reset_time"]).isoformat(),
                        "limit": limit,
                        "window": window
                    }
                )
            
            return await func(*args, request=request, api_key=api_key.credentials, **kwargs)
        return wrapper
    return decorator

# Endpoints with different rate limiting strategies

@app.get("/")
@limiter.limit("10/minute")
async def root(request: Request):
    """Root endpoint with basic rate limiting"""
    return {"message": "Hello World", "timestamp": datetime.now().isoformat()}

@app.get("/public")
@limiter.limit("30/minute")
async def public_endpoint(request: Request):
    """Public endpoint with higher rate limit"""
    return {"message": "Public endpoint", "timestamp": datetime.now().isoformat()}

@app.get("/user/profile")
@user_rate_limit(5, 60)  # 5 requests per minute per user
async def get_user_profile(request: Request, user: User = Depends(get_user_from_token)):
    """User profile endpoint with user-based rate limiting"""
    return {
        "user": user,
        "message": "User profile retrieved",
        "timestamp": datetime.now().isoformat()
    }

@app.post("/user/update")
@user_rate_limit(3, 300)  # 3 requests per 5 minutes per user
async def update_user_profile(
    request: Request,
    user: User = Depends(get_user_from_token),
    update_data: dict = None
):
    """Update user profile with stricter rate limiting"""
    return {
        "user": user,
        "message": "Profile updated",
        "timestamp": datetime.now().isoformat()
    }

@app.get("/api/data")
@api_key_rate_limit(100, 3600)  # 100 requests per hour per API key
async def get_api_data(request: Request, api_key: str = Depends(security)):
    """API data endpoint with API key-based rate limiting"""
    user_info = api_keys[api_key.credentials]
    return {
        "data": "Some API data",
        "api_key_name": user_info["name"],
        "timestamp": datetime.now().isoformat()
    }

@app.post("/api/write")
@api_key_rate_limit(50, 3600)  # 50 write requests per hour per API key
async def write_api_data(
    request: Request,
    api_key: str = Depends(security),
    data: dict = None
):
    """API write endpoint with stricter rate limiting"""
    user_info = api_keys[api_key.credentials]
    
    if "write" not in user_info["permissions"]:
        raise HTTPException(status_code=403, detail="Write permission required")
    
    return {
        "message": "Data written successfully",
        "api_key_name": user_info["name"],
        "timestamp": datetime.now().isoformat()
    }

@app.get("/admin/stats")
@user_rate_limit(10, 60)  # 10 requests per minute for admin
async def get_admin_stats(request: Request, user: User = Depends(get_user_from_token)):
    """Admin endpoint with role-based rate limiting"""
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    return {
        "stats": {
            "total_users": len(users_db),
            "total_api_keys": len(api_keys),
            "rate_limits": rate_limit_store
        },
        "timestamp": datetime.now().isoformat()
    }

@app.get("/premium/features")
@user_rate_limit(20, 60)  # 20 requests per minute for premium users
async def get_premium_features(request: Request, user: User = Depends(get_user_from_token)):
    """Premium features endpoint with role-based rate limiting"""
    if user.role not in ["admin", "premium"]:
        raise HTTPException(status_code=403, detail="Premium access required")
    
    return {
        "features": ["feature1", "feature2", "feature3"],
        "user_role": user.role,
        "timestamp": datetime.now().isoformat()
    }

# Rate limit information endpoints
@app.get("/rate-limits/info")
async def get_rate_limit_info(request: Request):
    """Get rate limit information for current IP"""
    ip = get_remote_address(request)
    key = f"ip:{ip}"
    
    # Get current rate limit status
    now = time.time()
    window = 60  # 1 minute window
    limit = 10   # 10 requests per minute
    
    rate_limit = check_rate_limit(key, limit, window)
    
    return {
        "ip": ip,
        "limit": limit,
        "remaining": rate_limit["remaining"],
        "reset_time": datetime.fromtimestamp(rate_limit["reset_time"]).isoformat(),
        "window": window
    }

@app.get("/rate-limits/user/info")
async def get_user_rate_limit_info(request: Request, user: User = Depends(get_user_from_token)):
    """Get rate limit information for current user"""
    key = get_rate_limit_key(request, user.id)
    
    # Get current rate limit status (5 requests per minute for users)
    now = time.time()
    window = 60  # 1 minute window
    limit = 5    # 5 requests per minute
    
    rate_limit = check_rate_limit(key, limit, window)
    
    return {
        "user_id": user.id,
        "username": user.username,
        "limit": limit,
        "remaining": rate_limit["remaining"],
        "reset_time": datetime.fromtimestamp(rate_limit["reset_time"]).isoformat(),
        "window": window
    }

@app.get("/rate-limits/api-key/info")
async def get_api_key_rate_limit_info(request: Request, api_key: str = Depends(security)):
    """Get rate limit information for current API key"""
    if api_key.credentials not in api_keys:
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    key = f"api_key:{api_key.credentials}"
    
    # Get current rate limit status (100 requests per hour for API keys)
    now = time.time()
    window = 3600  # 1 hour window
    limit = 100    # 100 requests per hour
    
    rate_limit = check_rate_limit(key, limit, window)
    
    user_info = api_keys[api_key.credentials]
    
    return {
        "api_key_name": user_info["name"],
        "limit": limit,
        "remaining": rate_limit["remaining"],
        "reset_time": datetime.fromtimestamp(rate_limit["reset_time"]).isoformat(),
        "window": window
    }

# Rate limit testing endpoints
@app.get("/test/rate-limit")
@limiter.limit("5/minute")
async def test_rate_limit(request: Request):
    """Test endpoint to demonstrate rate limiting"""
    return {
        "message": "Rate limit test successful",
        "timestamp": datetime.now().isoformat(),
        "remaining_requests": "Check headers for rate limit info"
    }

@app.get("/test/user-rate-limit")
@user_rate_limit(3, 60)  # 3 requests per minute
async def test_user_rate_limit(request: Request, user: User = Depends(get_user_from_token)):
    """Test endpoint for user-based rate limiting"""
    return {
        "message": "User rate limit test successful",
        "user": user.username,
        "timestamp": datetime.now().isoformat()
    }

@app.get("/test/api-key-rate-limit")
@api_key_rate_limit(10, 3600)  # 10 requests per hour
async def test_api_key_rate_limit(request: Request, api_key: str = Depends(security)):
    """Test endpoint for API key-based rate limiting"""
    user_info = api_keys[api_key.credentials]
    return {
        "message": "API key rate limit test successful",
        "api_key_name": user_info["name"],
        "timestamp": datetime.now().isoformat()
    }

# Health check
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "rate_limiting": "enabled",
        "redis_available": redis_available,
        "timestamp": datetime.now().isoformat()
    }

# Add middleware to app
@app.middleware("http")
async def add_rate_limit_headers(request: Request, call_next):
    """Add rate limit headers to all responses"""
    response = await call_next(request)
    
    # Add rate limit headers if not already present
    if "X-RateLimit-Limit" not in response.headers:
        response.headers["X-RateLimit-Limit"] = "10"
        response.headers["X-RateLimit-Remaining"] = "9"
        response.headers["X-RateLimit-Reset"] = str(int(time.time() + 60))
    
    return response

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
