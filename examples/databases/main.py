from fastapi import FastAPI, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_, or_, func
from typing import List, Optional
import models, schemas, database
from passlib.context import CryptContext
import uvicorn

# Create tables
models.Base.metadata.create_all(bind=database.engine)

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

app = FastAPI(
    title="Database Example",
    description="FastAPI with SQLAlchemy database operations",
    version="1.0.0"
)

# Utility functions
def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

# User operations
def get_user(db: Session, user_id: int):
    return db.query(models.User).filter(models.User.id == user_id).first()

def get_user_by_email(db: Session, email: str):
    return db.query(models.User).filter(models.User.email == email).first()

def get_user_by_username(db: Session, username: str):
    return db.query(models.User).filter(models.User.username == username).first()

def get_users(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.User).offset(skip).limit(limit).all()

def create_user(db: Session, user: schemas.UserCreate):
    hashed_password = get_password_hash(user.password)
    db_user = models.User(
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        hashed_password=hashed_password
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def update_user(db: Session, user_id: int, user_update: schemas.UserUpdate):
    db_user = get_user(db, user_id)
    if not db_user:
        return None
    
    update_data = user_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_user, field, value)
    
    db.commit()
    db.refresh(db_user)
    return db_user

def delete_user(db: Session, user_id: int):
    db_user = get_user(db, user_id)
    if db_user:
        db.delete(db_user)
        db.commit()
        return True
    return False

# Post operations
def get_post(db: Session, post_id: int):
    return db.query(models.Post).filter(models.Post.id == post_id).first()

def get_posts(db: Session, skip: int = 0, limit: int = 100, published_only: bool = False):
    query = db.query(models.Post)
    if published_only:
        query = query.filter(models.Post.published == True)
    return query.offset(skip).limit(limit).all()

def create_post(db: Session, post: schemas.PostCreate, author_id: int):
    db_post = models.Post(**post.dict(), author_id=author_id)
    db.add(db_post)
    db.commit()
    db.refresh(db_post)
    return db_post

def update_post(db: Session, post_id: int, post_update: schemas.PostUpdate):
    db_post = get_post(db, post_id)
    if not db_post:
        return None
    
    update_data = post_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_post, field, value)
    
    db.commit()
    db.refresh(db_post)
    return db_post

def delete_post(db: Session, post_id: int):
    db_post = get_post(db, post_id)
    if db_post:
        db.delete(db_post)
        db.commit()
        return True
    return False

# Comment operations
def get_comment(db: Session, comment_id: int):
    return db.query(models.Comment).filter(models.Comment.id == comment_id).first()

def get_comments_by_post(db: Session, post_id: int, skip: int = 0, limit: int = 100):
    return db.query(models.Comment).filter(models.Comment.post_id == post_id).offset(skip).limit(limit).all()

def create_comment(db: Session, comment: schemas.CommentCreate, author_id: int, post_id: int):
    db_comment = models.Comment(**comment.dict(), author_id=author_id, post_id=post_id)
    db.add(db_comment)
    db.commit()
    db.refresh(db_comment)
    return db_comment

# Product operations
def get_product(db: Session, product_id: int):
    return db.query(models.Product).filter(models.Product.id == product_id).first()

def get_products(db: Session, skip: int = 0, limit: int = 100, category: Optional[str] = None):
    query = db.query(models.Product)
    if category:
        query = query.filter(models.Product.category == category)
    return query.offset(skip).limit(limit).all()

def create_product(db: Session, product: schemas.ProductCreate):
    db_product = models.Product(**product.dict())
    db.add(db_product)
    db.commit()
    db.refresh(db_product)
    return db_product

def update_product(db: Session, product_id: int, product_update: schemas.ProductUpdate):
    db_product = get_product(db, product_id)
    if not db_product:
        return None
    
    update_data = product_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_product, field, value)
    
    db.commit()
    db.refresh(db_product)
    return db_product

def delete_product(db: Session, product_id: int):
    db_product = get_product(db, product_id)
    if db_product:
        db.delete(db_product)
        db.commit()
        return True
    return False

def search_products(db: Session, query: str, category: Optional[str] = None, 
                   min_price: Optional[float] = None, max_price: Optional[float] = None,
                   in_stock: Optional[bool] = None, skip: int = 0, limit: int = 100):
    """Advanced product search with multiple filters"""
    db_query = db.query(models.Product)
    
    # Text search
    if query:
        db_query = db_query.filter(
            or_(
                models.Product.name.ilike(f"%{query}%"),
                models.Product.description.ilike(f"%{query}%")
            )
        )
    
    # Category filter
    if category:
        db_query = db_query.filter(models.Product.category == category)
    
    # Price range filter
    if min_price is not None:
        db_query = db_query.filter(models.Product.price >= min_price)
    if max_price is not None:
        db_query = db_query.filter(models.Product.price <= max_price)
    
    # Stock filter
    if in_stock is not None:
        if in_stock:
            db_query = db_query.filter(models.Product.stock_quantity > 0)
        else:
            db_query = db_query.filter(models.Product.stock_quantity == 0)
    
    return db_query.offset(skip).limit(limit).all()

# Endpoints
@app.post("/users/", response_model=schemas.User, status_code=status.HTTP_201_CREATED)
def create_user_endpoint(user: schemas.UserCreate, db: Session = Depends(database.get_db)):
    """Create a new user"""
    # Check if username already exists
    db_user = get_user_by_username(db, username=user.username)
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    
    # Check if email already exists
    db_user = get_user_by_email(db, email=user.email)
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    return create_user(db=db, user=user)

@app.get("/users/", response_model=List[schemas.User])
def read_users(skip: int = 0, limit: int = 100, db: Session = Depends(database.get_db)):
    """Get all users with pagination"""
    users = get_users(db, skip=skip, limit=limit)
    return users

@app.get("/users/{user_id}", response_model=schemas.User)
def read_user(user_id: int, db: Session = Depends(database.get_db)):
    """Get a specific user by ID"""
    db_user = get_user(db, user_id=user_id)
    if db_user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return db_user

@app.put("/users/{user_id}", response_model=schemas.User)
def update_user_endpoint(user_id: int, user_update: schemas.UserUpdate, db: Session = Depends(database.get_db)):
    """Update a user"""
    db_user = update_user(db, user_id=user_id, user_update=user_update)
    if db_user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return db_user

@app.delete("/users/{user_id}")
def delete_user_endpoint(user_id: int, db: Session = Depends(database.get_db)):
    """Delete a user"""
    success = delete_user(db, user_id=user_id)
    if not success:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": "User deleted successfully"}

@app.get("/users/{user_id}/posts", response_model=List[schemas.Post])
def read_user_posts(user_id: int, db: Session = Depends(database.get_db)):
    """Get all posts by a specific user"""
    db_user = get_user(db, user_id=user_id)
    if db_user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return db_user.posts

@app.post("/posts/", response_model=schemas.Post, status_code=status.HTTP_201_CREATED)
def create_post_endpoint(post: schemas.PostCreate, author_id: int, db: Session = Depends(database.get_db)):
    """Create a new post"""
    # In a real app, you'd get author_id from the authenticated user
    db_user = get_user(db, user_id=author_id)
    if db_user is None:
        raise HTTPException(status_code=404, detail="Author not found")
    
    return create_post(db=db, post=post, author_id=author_id)

@app.get("/posts/", response_model=List[schemas.Post])
def read_posts(skip: int = 0, limit: int = 100, published_only: bool = False, 
               db: Session = Depends(database.get_db)):
    """Get all posts with optional published filter"""
    posts = get_posts(db, skip=skip, limit=limit, published_only=published_only)
    return posts

@app.get("/posts/{post_id}", response_model=schemas.Post)
def read_post(post_id: int, db: Session = Depends(database.get_db)):
    """Get a specific post by ID"""
    db_post = get_post(db, post_id=post_id)
    if db_post is None:
        raise HTTPException(status_code=404, detail="Post not found")
    return db_post

@app.put("/posts/{post_id}", response_model=schemas.Post)
def update_post_endpoint(post_id: int, post_update: schemas.PostUpdate, db: Session = Depends(database.get_db)):
    """Update a post"""
    db_post = update_post(db, post_id=post_id, post_update=post_update)
    if db_post is None:
        raise HTTPException(status_code=404, detail="Post not found")
    return db_post

@app.delete("/posts/{post_id}")
def delete_post_endpoint(post_id: int, db: Session = Depends(database.get_db)):
    """Delete a post"""
    success = delete_post(db, post_id=post_id)
    if not success:
        raise HTTPException(status_code=404, detail="Post not found")
    return {"message": "Post deleted successfully"}

@app.post("/posts/{post_id}/comments/", response_model=schemas.Comment, status_code=status.HTTP_201_CREATED)
def create_comment_endpoint(post_id: int, comment: schemas.CommentCreate, author_id: int, 
                           db: Session = Depends(database.get_db)):
    """Create a new comment on a post"""
    # Check if post exists
    db_post = get_post(db, post_id=post_id)
    if db_post is None:
        raise HTTPException(status_code=404, detail="Post not found")
    
    # Check if author exists
    db_user = get_user(db, user_id=author_id)
    if db_user is None:
        raise HTTPException(status_code=404, detail="Author not found")
    
    return create_comment(db=db, comment=comment, author_id=author_id, post_id=post_id)

@app.get("/posts/{post_id}/comments/", response_model=List[schemas.Comment])
def read_post_comments(post_id: int, skip: int = 0, limit: int = 100, 
                       db: Session = Depends(database.get_db)):
    """Get all comments for a specific post"""
    db_post = get_post(db, post_id=post_id)
    if db_post is None:
        raise HTTPException(status_code=404, detail="Post not found")
    
    comments = get_comments_by_post(db, post_id=post_id, skip=skip, limit=limit)
    return comments

@app.post("/products/", response_model=schemas.Product, status_code=status.HTTP_201_CREATED)
def create_product_endpoint(product: schemas.ProductCreate, db: Session = Depends(database.get_db)):
    """Create a new product"""
    return create_product(db=db, product=product)

@app.get("/products/", response_model=List[schemas.Product])
def read_products(skip: int = 0, limit: int = 100, category: Optional[str] = None,
                  db: Session = Depends(database.get_db)):
    """Get all products with optional category filter"""
    products = get_products(db, skip=skip, limit=limit, category=category)
    return products

@app.get("/products/search/")
def search_products_endpoint(
    query: Optional[str] = None,
    category: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    in_stock: Optional[bool] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(database.get_db)
):
    """Advanced product search with multiple filters"""
    products = search_products(
        db=db,
        query=query,
        category=category,
        min_price=min_price,
        max_price=max_price,
        in_stock=in_stock,
        skip=skip,
        limit=limit
    )
    return products

@app.get("/products/{product_id}", response_model=schemas.Product)
def read_product(product_id: int, db: Session = Depends(database.get_db)):
    """Get a specific product by ID"""
    db_product = get_product(db, product_id=product_id)
    if db_product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return db_product

@app.put("/products/{product_id}", response_model=schemas.Product)
def update_product_endpoint(product_id: int, product_update: schemas.ProductUpdate, 
                           db: Session = Depends(database.get_db)):
    """Update a product"""
    db_product = update_product(db, product_id=product_id, product_update=product_update)
    if db_product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return db_product

@app.delete("/products/{product_id}")
def delete_product_endpoint(product_id: int, db: Session = Depends(database.get_db)):
    """Delete a product"""
    success = delete_product(db, product_id=product_id)
    if not success:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"message": "Product deleted successfully"}

@app.get("/stats/")
def get_database_stats(db: Session = Depends(database.get_db)):
    """Get database statistics"""
    total_users = db.query(func.count(models.User.id)).scalar()
    total_posts = db.query(func.count(models.Post.id)).scalar()
    total_comments = db.query(func.count(models.Comment.id)).scalar()
    total_products = db.query(func.count(models.Product.id)).scalar()
    
    # Category statistics
    category_stats = db.query(
        models.Product.category,
        func.count(models.Product.id).label('count')
    ).filter(models.Product.category.isnot(None)).group_by(models.Product.category).all()
    
    return {
        "total_users": total_users,
        "total_posts": total_posts,
        "total_comments": total_comments,
        "total_products": total_products,
        "category_stats": [{"category": cat, "count": count} for cat, count in category_stats]
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
