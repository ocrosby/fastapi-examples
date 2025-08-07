# Basic FastAPI Example

This example demonstrates fundamental FastAPI concepts including routing, path parameters, query parameters, request/response models, and basic CRUD operations.

## Features Demonstrated

- **Basic Routing**: GET, POST, PUT, DELETE endpoints
- **Path Parameters**: Using path parameters with validation
- **Query Parameters**: Pagination, sorting, and filtering
- **Request/Response Models**: Pydantic models for data validation
- **Error Handling**: HTTP exceptions and proper status codes
- **Enum Types**: Using enums for constrained values
- **Field Validation**: Pydantic field constraints and validation
- **Documentation**: Comprehensive docstrings for OpenAPI docs

## Endpoints

### GET `/`
Root endpoint with welcome message

### GET `/health`
Health check endpoint

### GET `/items`
Get all items with pagination and sorting
- Query parameters: `skip`, `limit`, `sort_by`, `sort_order`

### GET `/items/{item_id}`
Get a specific item by ID
- Path parameter: `item_id` (integer)

### POST `/items`
Create a new item
- Request body: Item data (name, description, price, is_available)

### PUT `/items/{item_id}`
Update an existing item
- Path parameter: `item_id` (integer)
- Request body: Partial item data

### DELETE `/items/{item_id}`
Delete an item
- Path parameter: `item_id` (integer)

### GET `/items/search/{keyword}`
Search items by keyword
- Path parameter: `keyword` (string)
- Query parameter: `limit` (integer)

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

### Create an item
```bash
curl -X POST "http://localhost:8000/items" \
     -H "Content-Type: application/json" \
     -d '{
       "name": "New Item",
       "description": "A new item for testing",
       "price": 99.99,
       "is_available": true
     }'
```

### Get all items with pagination
```bash
curl "http://localhost:8000/items?skip=0&limit=5&sort_by=price&sort_order=desc"
```

### Get a specific item
```bash
curl "http://localhost:8000/items/1"
```

### Update an item
```bash
curl -X PUT "http://localhost:8000/items/1" \
     -H "Content-Type: application/json" \
     -d '{
       "price": 89.99,
       "is_available": false
     }'
```

### Search items
```bash
curl "http://localhost:8000/items/search/laptop?limit=10"
```

## Key Learning Points

1. **Pydantic Models**: Using BaseModel for request/response validation
2. **Field Validation**: Using Field() for constraints like min_length, gt, etc.
3. **Path Parameters**: Using Path() for parameter validation
4. **Query Parameters**: Using Query() for optional parameters with defaults
5. **HTTP Exceptions**: Proper error handling with HTTPException
6. **Enum Types**: Using enums for constrained string values
7. **Documentation**: Comprehensive docstrings that appear in OpenAPI docs

## Next Steps

After understanding this basic example, explore:
- [Authentication Example](../authentication/) - JWT and OAuth
- [Database Example](../databases/) - SQLAlchemy integration
- [Validation Example](../validation/) - Advanced Pydantic validation
- [Error Handling Example](../error-handling/) - Custom exception handlers
