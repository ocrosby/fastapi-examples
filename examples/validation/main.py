from fastapi import FastAPI, HTTPException, Query, Path, Body
from pydantic import BaseModel, Field, validator, root_validator, EmailStr, constr, conint, confloat
from typing import List, Optional, Dict, Any, Union
from datetime import datetime, date, timedelta
import re
import uvicorn
from enum import Enum

app = FastAPI(
    title="Validation Example",
    description="Comprehensive Pydantic validation examples",
    version="1.0.0"
)

# Enums
class UserRole(str, Enum):
    ADMIN = "admin"
    USER = "user"
    MODERATOR = "moderator"

class ProductCategory(str, Enum):
    ELECTRONICS = "electronics"
    CLOTHING = "clothing"
    BOOKS = "books"
    FOOD = "food"

class OrderStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"

# Basic validation models
class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, regex="^[a-zA-Z0-9_]+$")
    email: EmailStr
    full_name: str = Field(..., min_length=1, max_length=100)
    age: int = Field(..., ge=13, le=120)
    role: UserRole = UserRole.USER

class UserCreate(UserBase):
    password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str

    @validator('password')
    def validate_password_strength(cls, v):
        """Validate password strength"""
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not re.search(r'[a-z]', v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not re.search(r'\d', v):
            raise ValueError('Password must contain at least one digit')
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', v):
            raise ValueError('Password must contain at least one special character')
        return v

    @validator('confirm_password')
    def validate_password_confirmation(cls, v, values):
        """Validate password confirmation"""
        if 'password' in values and v != values['password']:
            raise ValueError('Passwords do not match')
        return v

class UserUpdate(BaseModel):
    username: Optional[str] = Field(None, min_length=3, max_length=50, regex="^[a-zA-Z0-9_]+$")
    email: Optional[EmailStr] = None
    full_name: Optional[str] = Field(None, min_length=1, max_length=100)
    age: Optional[int] = Field(None, ge=13, le=120)
    role: Optional[UserRole] = None

class User(UserBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

# Product validation with complex constraints
class ProductBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=200, description="Product name")
    description: Optional[str] = Field(None, max_length=1000, description="Product description")
    price: float = Field(..., gt=0, le=1000000, description="Product price")
    category: ProductCategory
    stock_quantity: int = Field(..., ge=0, description="Available stock")
    tags: List[str] = Field(default_factory=list, max_items=10, description="Product tags")

    @validator('name')
    def validate_name_not_empty(cls, v):
        """Ensure name is not just whitespace"""
        if not v.strip():
            raise ValueError('Name cannot be empty or just whitespace')
        return v.strip()

    @validator('price')
    def validate_price_precision(cls, v):
        """Validate price has at most 2 decimal places"""
        if round(v, 2) != v:
            raise ValueError('Price must have at most 2 decimal places')
        return v

    @validator('tags')
    def validate_tags(cls, v):
        """Validate tags are unique and not empty"""
        if len(set(v)) != len(v):
            raise ValueError('Tags must be unique')
        for tag in v:
            if not tag.strip():
                raise ValueError('Tags cannot be empty')
        return [tag.strip() for tag in v]

class ProductCreate(ProductBase):
    pass

class ProductUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    price: Optional[float] = Field(None, gt=0, le=1000000)
    category: Optional[ProductCategory] = None
    stock_quantity: Optional[int] = Field(None, ge=0)
    tags: Optional[List[str]] = Field(None, max_items=10)

    @validator('price')
    def validate_price_precision(cls, v):
        if v is not None and round(v, 2) != v:
            raise ValueError('Price must have at most 2 decimal places')
        return v

class Product(ProductBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

# Address validation
class Address(BaseModel):
    street: str = Field(..., min_length=1, max_length=200)
    city: str = Field(..., min_length=1, max_length=100)
    state: str = Field(..., min_length=2, max_length=2, regex="^[A-Z]{2}$")
    zip_code: str = Field(..., regex="^[0-9]{5}(-[0-9]{4})?$")
    country: str = Field(..., min_length=2, max_length=3, regex="^[A-Z]{2,3}$")

    @validator('zip_code')
    def validate_zip_code_format(cls, v):
        """Validate US zip code format"""
        if not re.match(r'^\d{5}(-\d{4})?$', v):
            raise ValueError('Invalid zip code format')
        return v

# Order validation with complex business rules
class OrderItem(BaseModel):
    product_id: int = Field(..., gt=0)
    quantity: int = Field(..., gt=0, le=100)
    unit_price: float = Field(..., gt=0)

    @validator('unit_price')
    def validate_unit_price(cls, v):
        if round(v, 2) != v:
            raise ValueError('Unit price must have at most 2 decimal places')
        return v

class OrderCreate(BaseModel):
    customer_id: int = Field(..., gt=0)
    items: List[OrderItem] = Field(..., min_items=1, max_items=50)
    shipping_address: Address
    billing_address: Optional[Address] = None
    notes: Optional[str] = Field(None, max_length=500)

    @root_validator
    def validate_order(cls, values):
        """Validate order-level business rules"""
        items = values.get('items', [])
        billing_address = values.get('billing_address')
        shipping_address = values.get('shipping_address')

        # Validate total order value
        total_value = sum(item.quantity * item.unit_price for item in items)
        if total_value > 10000:
            raise ValueError('Order total cannot exceed $10,000')

        # Validate item quantities
        for item in items:
            if item.quantity > 50:
                raise ValueError(f'Quantity for product {item.product_id} cannot exceed 50')

        # If no billing address provided, use shipping address
        if billing_address is None:
            values['billing_address'] = shipping_address

        return values

class Order(BaseModel):
    id: int
    customer_id: int
    items: List[OrderItem]
    shipping_address: Address
    billing_address: Address
    status: OrderStatus
    total_amount: float
    created_at: datetime
    updated_at: Optional[datetime] = None
    notes: Optional[str] = None

    class Config:
        from_attributes = True

# Complex validation with dependencies
class PaymentMethod(str, Enum):
    CREDIT_CARD = "credit_card"
    DEBIT_CARD = "debit_card"
    BANK_TRANSFER = "bank_transfer"
    PAYPAL = "paypal"

class CreditCardInfo(BaseModel):
    card_number: str = Field(..., regex="^[0-9]{16}$")
    expiry_month: int = Field(..., ge=1, le=12)
    expiry_year: int = Field(..., ge=2024, le=2030)
    cvv: str = Field(..., regex="^[0-9]{3,4}$")
    cardholder_name: str = Field(..., min_length=1, max_length=100)

    @validator('card_number')
    def validate_card_number(cls, v):
        """Validate credit card number using Luhn algorithm"""
        if not cls.luhn_check(v):
            raise ValueError('Invalid credit card number')
        return v

    @staticmethod
    def luhn_check(card_number: str) -> bool:
        """Luhn algorithm for credit card validation"""
        digits = [int(d) for d in card_number]
        odd_digits = digits[-1::-2]
        even_digits = digits[-2::-2]
        checksum = sum(odd_digits)
        for d in even_digits:
            checksum += sum(divmod(d * 2, 10))
        return checksum % 10 == 0

class PaymentInfo(BaseModel):
    method: PaymentMethod
    credit_card: Optional[CreditCardInfo] = None
    paypal_email: Optional[EmailStr] = None

    @validator('credit_card')
    def validate_credit_card_for_method(cls, v, values):
        """Validate credit card info is provided for credit card payments"""
        method = values.get('method')
        if method in [PaymentMethod.CREDIT_CARD, PaymentMethod.DEBIT_CARD] and not v:
            raise ValueError('Credit card information is required for card payments')
        return v

    @validator('paypal_email')
    def validate_paypal_email_for_method(cls, v, values):
        """Validate PayPal email is provided for PayPal payments"""
        method = values.get('method')
        if method == PaymentMethod.PAYPAL and not v:
            raise ValueError('PayPal email is required for PayPal payments')
        return v

# Search and filter validation
class SearchFilters(BaseModel):
    query: Optional[str] = Field(None, min_length=1, max_length=100)
    category: Optional[ProductCategory] = None
    min_price: Optional[float] = Field(None, ge=0)
    max_price: Optional[float] = Field(None, ge=0)
    in_stock: Optional[bool] = None
    sort_by: Optional[str] = Field(None, regex="^(name|price|created_at)$")
    sort_order: Optional[str] = Field(None, regex="^(asc|desc)$")

    @validator('max_price')
    def validate_price_range(cls, v, values):
        """Validate max_price is greater than min_price"""
        min_price = values.get('min_price')
        if min_price is not None and v is not None and v <= min_price:
            raise ValueError('max_price must be greater than min_price')
        return v

# API endpoints
@app.post("/users", response_model=User, status_code=201)
async def create_user(user: UserCreate):
    """Create a new user with validation"""
    # In a real app, you'd save to database
    return User(
        id=1,
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        age=user.age,
        role=user.role,
        created_at=datetime.now()
    )

@app.put("/users/{user_id}", response_model=User)
async def update_user(user_id: int = Path(..., gt=0), user_update: UserUpdate = Body(...)):
    """Update user with validation"""
    # In a real app, you'd update in database
    return User(
        id=user_id,
        username=user_update.username or "updated_user",
        email=user_update.email or "updated@example.com",
        full_name=user_update.full_name or "Updated User",
        age=user_update.age or 25,
        role=user_update.role or UserRole.USER,
        created_at=datetime.now()
    )

@app.post("/products", response_model=Product, status_code=201)
async def create_product(product: ProductCreate):
    """Create a new product with validation"""
    return Product(
        id=1,
        name=product.name,
        description=product.description,
        price=product.price,
        category=product.category,
        stock_quantity=product.stock_quantity,
        tags=product.tags,
        created_at=datetime.now()
    )

@app.post("/orders", response_model=Order, status_code=201)
async def create_order(order: OrderCreate):
    """Create a new order with validation"""
    # Calculate total amount
    total_amount = sum(item.quantity * item.unit_price for item in order.items)
    
    return Order(
        id=1,
        customer_id=order.customer_id,
        items=order.items,
        shipping_address=order.shipping_address,
        billing_address=order.billing_address,
        status=OrderStatus.PENDING,
        total_amount=total_amount,
        created_at=datetime.now(),
        notes=order.notes
    )

@app.post("/payments/validate")
async def validate_payment(payment: PaymentInfo):
    """Validate payment information"""
    return {
        "valid": True,
        "method": payment.method,
        "message": "Payment information is valid"
    }

@app.get("/products/search")
async def search_products(
    query: Optional[str] = Query(None, min_length=1, max_length=100),
    category: Optional[ProductCategory] = Query(None),
    min_price: Optional[float] = Query(None, ge=0),
    max_price: Optional[float] = Query(None, ge=0),
    in_stock: Optional[bool] = Query(None),
    sort_by: Optional[str] = Query(None, regex="^(name|price|created_at)$"),
    sort_order: Optional[str] = Query(None, regex="^(asc|desc)$")
):
    """Search products with query parameter validation"""
    # Validate price range
    if min_price is not None and max_price is not None and max_price <= min_price:
        raise HTTPException(status_code=400, detail="max_price must be greater than min_price")
    
    # In a real app, you'd search the database
    return {
        "query": query,
        "filters": {
            "category": category,
            "min_price": min_price,
            "max_price": max_price,
            "in_stock": in_stock
        },
        "sort": {
            "by": sort_by,
            "order": sort_order
        },
        "results": []
    }

@app.get("/users/{user_id}/orders")
async def get_user_orders(
    user_id: int = Path(..., gt=0),
    status: Optional[OrderStatus] = Query(None),
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0)
):
    """Get user orders with path and query parameter validation"""
    return {
        "user_id": user_id,
        "status": status,
        "limit": limit,
        "offset": offset,
        "orders": []
    }

# Validation error handling
@app.exception_handler(ValueError)
async def validation_exception_handler(request, exc):
    """Handle validation errors"""
    return {
        "error": "Validation Error",
        "message": str(exc),
        "type": "validation_error"
    }

# Health check
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "validation": "enabled"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
