# Database Example

This example demonstrates FastAPI integration with SQLAlchemy for database operations, including relationships, CRUD operations, and advanced queries.

## Features Demonstrated

- **SQLAlchemy Integration**: ORM setup with SQLAlchemy
- **Database Models**: User, Post, Comment, and Product models with relationships
- **CRUD Operations**: Create, Read, Update, Delete operations for all entities
- **Database Relationships**: One-to-many and many-to-many relationships
- **Advanced Queries**: Complex filtering, searching, and aggregation
- **Pagination**: Proper pagination for large datasets
- **Data Validation**: Pydantic schemas for request/response validation
- **Database Statistics**: Aggregation queries and statistics

## Database Schema

### Users Table
- `id`: Primary key
- `username`: Unique username
- `email`: Unique email address
- `full_name`: Optional full name
- `hashed_password`: Encrypted password
- `is_active`: Account status
- `created_at`: Creation timestamp
- `updated_at`: Last update timestamp

### Posts Table
- `id`: Primary key
- `title`: Post title
- `content`: Post content
- `published`: Publication status
- `author_id`: Foreign key to users
- `created_at`: Creation timestamp
- `updated_at`: Last update timestamp

### Comments Table
- `id`: Primary key
- `content`: Comment content
- `author_id`: Foreign key to users
- `post_id`: Foreign key to posts
- `created_at`: Creation timestamp
- `updated_at`: Last update timestamp

### Products Table
- `id`: Primary key
- `name`: Product name
- `description`: Product description
- `price`: Product price
- `stock_quantity`: Available stock
- `category`: Product category
- `is_active`: Product status
- `created_at`: Creation timestamp
- `updated_at`: Last update timestamp

## Relationships

- **User → Posts**: One-to-many (one user can have many posts)
- **User → Comments**: One-to-many (one user can have many comments)
- **Post → Comments**: One-to-many (one post can have many comments)

## Endpoints

### User Management

#### POST `/users/`
Create a new user
- **Request Body**: User creation data (username, email, password, etc.)
- **Response**: Created user information

#### GET `/users/`
Get all users with pagination
- **Query Parameters**: `skip`, `limit`
- **Response**: List of users

#### GET `/users/{user_id}`
Get a specific user by ID
- **Path Parameter**: `user_id`
- **Response**: User information

#### PUT `/users/{user_id}`
Update a user
- **Path Parameter**: `user_id`
- **Request Body**: Partial user update data
- **Response**: Updated user information

#### DELETE `/users/{user_id}`
Delete a user
- **Path Parameter**: `user_id`
- **Response**: Success message

#### GET `/users/{user_id}/posts`
Get all posts by a specific user
- **Path Parameter**: `user_id`
- **Response**: List of posts by the user

### Post Management

#### POST `/posts/`
Create a new post
- **Request Body**: Post creation data (title, content, published)
- **Query Parameter**: `author_id` (in real app, get from authenticated user)
- **Response**: Created post information

#### GET `/posts/`
Get all posts with optional filtering
- **Query Parameters**: `skip`, `limit`, `published_only`
- **Response**: List of posts

#### GET `/posts/{post_id}`
Get a specific post by ID
- **Path Parameter**: `post_id`
- **Response**: Post information

#### PUT `/posts/{post_id}`
Update a post
- **Path Parameter**: `post_id`
- **Request Body**: Partial post update data
- **Response**: Updated post information

#### DELETE `/posts/{post_id}`
Delete a post
- **Path Parameter**: `post_id`
- **Response**: Success message

### Comment Management

#### POST `/posts/{post_id}/comments/`
Create a new comment on a post
- **Path Parameter**: `post_id`
- **Request Body**: Comment creation data (content)
- **Query Parameter**: `author_id` (in real app, get from authenticated user)
- **Response**: Created comment information

#### GET `/posts/{post_id}/comments/`
Get all comments for a specific post
- **Path Parameter**: `post_id`
- **Query Parameters**: `skip`, `limit`
- **Response**: List of comments

### Product Management

#### POST `/products/`
Create a new product
- **Request Body**: Product creation data (name, description, price, etc.)
- **Response**: Created product information

#### GET `/products/`
Get all products with optional category filtering
- **Query Parameters**: `skip`, `limit`, `category`
- **Response**: List of products

#### GET `/products/search/`
Advanced product search with multiple filters
- **Query Parameters**: `query`, `category`, `min_price`, `max_price`, `in_stock`, `skip`, `limit`
- **Response**: Filtered list of products

#### GET `/products/{product_id}`
Get a specific product by ID
- **Path Parameter**: `product_id`
- **Response**: Product information

#### PUT `/products/{product_id}`
Update a product
- **Path Parameter**: `product_id`
- **Request Body**: Partial product update data
- **Response**: Updated product information

#### DELETE `/products/{product_id}`
Delete a product
- **Path Parameter**: `product_id`
- **Response**: Success message

### Statistics

#### GET `/stats/`
Get database statistics
- **Response**: Counts of users, posts, comments, products, and category statistics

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

### 1. Create a user
```bash
curl -X POST "http://localhost:8000/users/" \
     -H "Content-Type: application/json" \
     -d '{
       "username": "john_doe",
       "email": "john@example.com",
       "full_name": "John Doe",
       "password": "securepassword123"
     }'
```

### 2. Create a post
```bash
curl -X POST "http://localhost:8000/posts/?author_id=1" \
     -H "Content-Type: application/json" \
     -d '{
       "title": "My First Post",
       "content": "This is the content of my first post.",
       "published": true
     }'
```

### 3. Create a comment
```bash
curl -X POST "http://localhost:8000/posts/1/comments/?author_id=1" \
     -H "Content-Type: application/json" \
     -d '{
       "content": "Great post! Thanks for sharing."
     }'
```

### 4. Create a product
```bash
curl -X POST "http://localhost:8000/products/" \
     -H "Content-Type: application/json" \
     -d '{
       "name": "Laptop",
       "description": "High-performance laptop",
       "price": 999.99,
       "stock_quantity": 10,
       "category": "Electronics"
     }'
```

### 5. Search products
```bash
curl "http://localhost:8000/products/search/?query=laptop&min_price=500&max_price=1500&in_stock=true"
```

### 6. Get database statistics
```bash
curl "http://localhost:8000/stats/"
```

## Key Learning Points

1. **SQLAlchemy Setup**: Database engine, session management, and base model
2. **Model Relationships**: Defining relationships between tables
3. **CRUD Operations**: Complete Create, Read, Update, Delete operations
4. **Advanced Queries**: Complex filtering, searching, and aggregation
5. **Pagination**: Proper pagination for large datasets
6. **Data Validation**: Using Pydantic schemas with SQLAlchemy models
7. **Error Handling**: Proper error handling for database operations
8. **Database Statistics**: Using SQLAlchemy functions for aggregation

## Database Configuration

The example uses SQLite for simplicity. For production, you can easily switch to PostgreSQL:

```python
# In database.py
SQLALCHEMY_DATABASE_URL = "postgresql://user:password@localhost/dbname"
```

## Next Steps

After understanding this database example, explore:
- [Authentication Example](../authentication/) - Add JWT authentication
- [Testing Example](../testing/) - Write tests for database operations
- [Background Tasks Example](../background-tasks/) - Async database operations
- [Caching Example](../caching/) - Cache database queries
