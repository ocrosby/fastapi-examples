from datetime import datetime, timedelta
from typing import Optional, List
from fastapi import FastAPI, Depends, HTTPException, status, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials, OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr
from jose import JWTError, jwt
from passlib.context import CryptContext
import uvicorn

# Configuration
SECRET_KEY = "your-secret-key-here-change-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# OAuth2 scheme for token authentication
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# HTTP Bearer scheme for manual token handling
security = HTTPBearer()

app = FastAPI(
    title="Authentication Example",
    description="JWT authentication with role-based access control",
    version="1.0.0"
)

# Pydantic models
class User(BaseModel):
    id: int
    username: str
    email: str
    full_name: Optional[str] = None
    disabled: bool = False
    role: str = "user"

class UserInDB(User):
    hashed_password: str

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    full_name: Optional[str] = None
    password: str
    role: str = "user"

class Token(BaseModel):
    access_token: str
    token_type: str
    expires_in: int

class TokenData(BaseModel):
    username: Optional[str] = None

class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    full_name: Optional[str] = None
    role: str
    disabled: bool

# In-memory user database (replace with real database in production)
users_db = {
    "admin": {
        "id": 1,
        "username": "admin",
        "email": "admin@example.com",
        "full_name": "Administrator",
        "hashed_password": pwd_context.hash("admin123"),
        "disabled": False,
        "role": "admin"
    },
    "user1": {
        "id": 2,
        "username": "user1",
        "email": "user1@example.com",
        "full_name": "John Doe",
        "hashed_password": pwd_context.hash("password123"),
        "disabled": False,
        "role": "user"
    },
    "moderator": {
        "id": 3,
        "username": "moderator",
        "email": "moderator@example.com",
        "full_name": "Jane Smith",
        "hashed_password": pwd_context.hash("mod123"),
        "disabled": False,
        "role": "moderator"
    }
}

# Utility functions
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def get_user(username: str) -> Optional[UserInDB]:
    if username in users_db:
        user_dict = users_db[username]
        return UserInDB(**user_dict)
    return None

def authenticate_user(username: str, password: str) -> Optional[UserInDB]:
    user = get_user(username)
    if not user:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(token: str = Depends(oauth2_scheme)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
        token_data = TokenData(username=username)
    except JWTError:
        raise credentials_exception
    user = get_user(username=token_data.username)
    if user is None:
        raise credentials_exception
    return user

async def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

def require_role(required_role: str):
    """Dependency to check if user has required role"""
    def role_checker(current_user: User = Depends(get_current_active_user)) -> User:
        if current_user.role != required_role and current_user.role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{required_role}' required"
            )
        return current_user
    return role_checker

# Endpoints
@app.post("/register", response_model=UserResponse)
async def register_user(user: UserCreate):
    """
    Register a new user
    
    - **user**: User registration data
    """
    if user.username in users_db:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already registered"
        )
    
    # Check if email is already used
    for existing_user in users_db.values():
        if existing_user["email"] == user.email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
    
    # Create new user
    new_user_id = max(u["id"] for u in users_db.values()) + 1
    hashed_password = get_password_hash(user.password)
    
    new_user = {
        "id": new_user_id,
        "username": user.username,
        "email": user.email,
        "full_name": user.full_name,
        "hashed_password": hashed_password,
        "disabled": False,
        "role": user.role
    }
    
    users_db[user.username] = new_user
    
    return UserResponse(**{k: v for k, v in new_user.items() if k != "hashed_password"})

@app.post("/token", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    """
    Login to get access token
    
    - **form_data**: Username and password form data
    """
    user = authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60
    }

@app.get("/users/me", response_model=UserResponse)
async def read_users_me(current_user: User = Depends(get_current_active_user)):
    """
    Get current user information
    
    - **current_user**: Current authenticated user
    """
    return UserResponse(**current_user.dict())

@app.get("/users", response_model=List[UserResponse])
async def get_all_users(current_user: User = Depends(require_role("admin"))):
    """
    Get all users (admin only)
    
    - **current_user**: Current authenticated user (must be admin)
    """
    return [UserResponse(**{k: v for k, v in user.items() if k != "hashed_password"}) 
            for user in users_db.values()]

@app.put("/users/{username}/disable")
async def disable_user(
    username: str,
    current_user: User = Depends(require_role("admin"))
):
    """
    Disable a user (admin only)
    
    - **username**: Username to disable
    - **current_user**: Current authenticated user (must be admin)
    """
    if username not in users_db:
        raise HTTPException(status_code=404, detail="User not found")
    
    users_db[username]["disabled"] = True
    return {"message": f"User {username} disabled"}

@app.put("/users/{username}/enable")
async def enable_user(
    username: str,
    current_user: User = Depends(require_role("admin"))
):
    """
    Enable a user (admin only)
    
    - **username**: Username to enable
    - **current_user**: Current authenticated user (must be admin)
    """
    if username not in users_db:
        raise HTTPException(status_code=404, detail="User not found")
    
    users_db[username]["disabled"] = False
    return {"message": f"User {username} enabled"}

@app.get("/public")
async def public_endpoint():
    """Public endpoint - no authentication required"""
    return {"message": "This is a public endpoint"}

@app.get("/user-only")
async def user_only_endpoint(current_user: User = Depends(get_current_active_user)):
    """User-only endpoint - requires authentication"""
    return {"message": f"Hello {current_user.username}, this is a user-only endpoint"}

@app.get("/moderator-only")
async def moderator_only_endpoint(current_user: User = Depends(require_role("moderator"))):
    """Moderator-only endpoint - requires moderator role"""
    return {"message": f"Hello {current_user.username}, this is a moderator-only endpoint"}

@app.get("/admin-only")
async def admin_only_endpoint(current_user: User = Depends(require_role("admin"))):
    """Admin-only endpoint - requires admin role"""
    return {"message": f"Hello {current_user.username}, this is an admin-only endpoint"}

@app.get("/users/{username}", response_model=UserResponse)
async def get_user_by_username(
    username: str,
    current_user: User = Depends(get_current_active_user)
):
    """
    Get user by username (users can see their own profile, admins can see all)
    
    - **username**: Username to get
    - **current_user**: Current authenticated user
    """
    if username not in users_db:
        raise HTTPException(status_code=404, detail="User not found")
    
    user_data = users_db[username]
    
    # Users can only see their own profile, admins can see all
    if current_user.username != username and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this user"
        )
    
    return UserResponse(**{k: v for k, v in user_data.items() if k != "hashed_password"})

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
