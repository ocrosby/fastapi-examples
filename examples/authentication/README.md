# Authentication Example

This example demonstrates JWT (JSON Web Token) authentication with role-based access control (RBAC) in FastAPI.

## Features Demonstrated

- **JWT Token Authentication**: Secure token-based authentication
- **Password Hashing**: Secure password storage using bcrypt
- **Role-Based Access Control**: Different access levels (user, moderator, admin)
- **User Registration**: New user registration with validation
- **Token Management**: Access token creation and validation
- **Protected Endpoints**: Endpoints with different authentication requirements
- **User Management**: Admin-only user management features

## Pre-configured Users

The example comes with three pre-configured users:

| Username | Password | Role | Description |
|----------|----------|------|-------------|
| admin | admin123 | admin | Full access to all endpoints |
| user1 | password123 | user | Basic user access |
| moderator | mod123 | moderator | Moderator-level access |

## Endpoints

### Public Endpoints (No Authentication Required)

#### POST `/register`
Register a new user
- **Request Body**: User registration data (username, email, password, etc.)
- **Response**: Created user information (without password)

#### POST `/token`
Login to get access token
- **Form Data**: username, password
- **Response**: Access token with expiration

#### GET `/public`
Public endpoint - no authentication required
- **Response**: Public message

### Protected Endpoints (Authentication Required)

#### GET `/users/me`
Get current user information
- **Authentication**: Required
- **Response**: Current user's profile

#### GET `/user-only`
User-only endpoint
- **Authentication**: Required
- **Response**: Personalized message

#### GET `/users/{username}`
Get user by username
- **Authentication**: Required
- **Authorization**: Users can see their own profile, admins can see all
- **Response**: User profile

### Role-Based Endpoints

#### GET `/moderator-only`
Moderator-only endpoint
- **Authentication**: Required
- **Authorization**: Moderator or admin role required
- **Response**: Moderator-specific message

#### GET `/admin-only`
Admin-only endpoint
- **Authentication**: Required
- **Authorization**: Admin role required
- **Response**: Admin-specific message

### Admin-Only Endpoints

#### GET `/users`
Get all users
- **Authentication**: Required
- **Authorization**: Admin role required
- **Response**: List of all users

#### PUT `/users/{username}/disable`
Disable a user
- **Authentication**: Required
- **Authorization**: Admin role required
- **Response**: Confirmation message

#### PUT `/users/{username}/enable`
Enable a user
- **Authentication**: Required
- **Authorization**: Admin role required
- **Response**: Confirmation message

## Running the Example

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run the application:
   ```bash
   uvicorn main:app --reload
   ```

3. Visit the interactive documentation:
   - Swagger UI: http://localhost:8000/docs
   - ReDoc: http://localhost:8000/redoc

## Example Usage

### 1. Register a new user
```bash
curl -X POST "http://localhost:8000/register" \
     -H "Content-Type: application/json" \
     -d '{
       "username": "newuser",
       "email": "newuser@example.com",
       "full_name": "New User",
       "password": "securepassword123",
       "role": "user"
     }'
```

### 2. Login to get access token
```bash
curl -X POST "http://localhost:8000/token" \
     -H "Content-Type: application/x-www-form-urlencoded" \
     -d "username=user1&password=password123"
```

### 3. Use the access token
```bash
# Get current user info
curl -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
     "http://localhost:8000/users/me"

# Access user-only endpoint
curl -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
     "http://localhost:8000/user-only"

# Access moderator-only endpoint (as moderator)
curl -H "Authorization: Bearer MODERATOR_TOKEN" \
     "http://localhost:8000/moderator-only"

# Access admin-only endpoint (as admin)
curl -H "Authorization: Bearer ADMIN_TOKEN" \
     "http://localhost:8000/admin-only"
```

### 4. Admin operations
```bash
# Get all users (as admin)
curl -H "Authorization: Bearer ADMIN_TOKEN" \
     "http://localhost:8000/users"

# Disable a user (as admin)
curl -X PUT -H "Authorization: Bearer ADMIN_TOKEN" \
     "http://localhost:8000/users/user1/disable"

# Enable a user (as admin)
curl -X PUT -H "Authorization: Bearer ADMIN_TOKEN" \
     "http://localhost:8000/users/user1/enable"
```

## Key Learning Points

1. **JWT Token Creation**: Using `python-jose` for JWT encoding/decoding
2. **Password Security**: Using `passlib` with bcrypt for password hashing
3. **OAuth2 Integration**: Using FastAPI's built-in OAuth2PasswordBearer
4. **Dependency Injection**: Creating reusable authentication dependencies
5. **Role-Based Access**: Implementing role checking with custom dependencies
6. **Token Validation**: Proper JWT token validation and error handling
7. **Security Headers**: Proper HTTP security headers for authentication errors

## Security Considerations

- **Secret Key**: Change the `SECRET_KEY` in production
- **Password Hashing**: Always hash passwords, never store plain text
- **Token Expiration**: Set appropriate token expiration times
- **HTTPS**: Always use HTTPS in production
- **Rate Limiting**: Implement rate limiting for login endpoints
- **Input Validation**: Validate all user inputs

## Next Steps

After understanding this authentication example, explore:
- [Database Example](../databases/) - Store users in a real database
- [Error Handling Example](../error-handling/) - Custom authentication errors
- [Rate Limiting Example](../rate-limiting/) - Protect against brute force attacks
- [WebSocket Example](../websockets/) - Real-time authenticated connections
