# FastAPI Examples

A comprehensive collection of FastAPI examples demonstrating various features, patterns, and best practices.

## Directory Structure

```
examples/
├── basic/                    # Basic FastAPI setup and routing
├── authentication/           # JWT, OAuth, session-based auth
├── databases/               # SQLAlchemy, async databases, migrations
├── websockets/              # Real-time communication
├── file-uploads/            # File upload handling
├── background-tasks/        # Background task processing
├── testing/                 # Unit and integration tests
├── dependency-injection/    # Dependency injection patterns
├── validation/              # Pydantic models and validation
├── error-handling/          # Custom error handling
├── rate-limiting/           # Rate limiting and throttling
├── caching/                 # Redis caching examples
├── async-operations/        # Async/await patterns
├── websocket-chat/          # Real-time chat application
├── rest-api/                # Complete REST API examples
├── graphql/                 # GraphQL with FastAPI
└── openapi-docs/            # Custom OpenAPI documentation
```

## Getting Started

Each example directory contains:
- `main.py` - The main FastAPI application
- `requirements.txt` - Python dependencies
- `README.md` - Specific documentation for that example
- Additional files as needed (models, schemas, etc.)

## Running Examples

1. Navigate to any example directory:
   ```bash
   cd examples/basic
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the application:
   ```bash
   uvicorn main:app --reload
   ```

4. Visit the interactive docs at `http://localhost:8000/docs`

## Example Categories

### Basic
- Simple routing and endpoints
- Path parameters and query parameters
- Request/response models
- Static file serving

### Authentication
- JWT token authentication
- OAuth2 with different providers
- Session-based authentication
- Role-based access control

### Databases
- SQLAlchemy integration
- Async database operations
- Database migrations
- Connection pooling

### WebSockets
- Real-time bidirectional communication
- Connection management
- Broadcasting messages
- WebSocket authentication

### File Uploads
- Single and multiple file uploads
- File validation and processing
- Image upload with resizing
- Progress tracking

### Background Tasks
- Long-running task processing
- Celery integration
- Task queues
- Progress monitoring

### Testing
- Unit tests with pytest
- Integration tests
- Test databases
- Mocking external services

### Dependency Injection
- Custom dependencies
- Shared dependencies
- Dependency scopes
- Factory patterns

### Validation
- Pydantic model validation
- Custom validators
- Field constraints
- Nested models

### Error Handling
- Custom exception handlers
- HTTP status codes
- Error response models
- Logging and monitoring

### Rate Limiting
- Request throttling
- IP-based limiting
- User-based limiting
- Distributed rate limiting

### Caching
- Redis integration
- Response caching
- Cache invalidation
- Distributed caching

### Async Operations
- Async/await patterns
- Concurrent operations
- Async database queries
- Background processing

### WebSocket Chat
- Real-time chat application
- User management
- Message broadcasting
- Room-based chat

### REST API
- Complete CRUD operations
- Resource management
- API versioning
- Pagination and filtering

### GraphQL
- GraphQL with FastAPI
- Schema definition
- Resolvers
- Subscriptions

### OpenAPI Docs
- Custom documentation
- Schema customization
- API descriptions
- Example requests/responses

## Contributing

Feel free to add new examples or improve existing ones. Each example should be:
- Self-contained
- Well-documented
- Follow FastAPI best practices
- Include proper error handling
- Have clear requirements

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
