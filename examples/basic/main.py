from fastapi import FastAPI, Path, Query, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum
import uvicorn

app = FastAPI(
    title="Basic FastAPI Example",
    description="A simple FastAPI application demonstrating basic concepts",
    version="1.0.0"
)

# Pydantic models for request/response
class Item(BaseModel):
    id: int
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    price: float = Field(..., gt=0)
    is_available: bool = True

class ItemCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    price: float = Field(..., gt=0)
    is_available: bool = True

class ItemUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    price: Optional[float] = Field(None, gt=0)
    is_available: Optional[bool] = None

class SortOrder(str, Enum):
    asc = "asc"
    desc = "desc"

# In-memory storage for demo
items_db = {
    1: Item(id=1, name="Laptop", description="High-performance laptop", price=999.99, is_available=True),
    2: Item(id=2, name="Mouse", description="Wireless mouse", price=29.99, is_available=True),
    3: Item(id=3, name="Keyboard", description="Mechanical keyboard", price=149.99, is_available=False),
}

@app.get("/")
async def root():
    """Root endpoint with welcome message"""
    return {"message": "Welcome to FastAPI Basic Example!", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": "2024-01-01T00:00:00Z"}

@app.get("/items", response_model=List[Item])
async def get_items(
    skip: int = Query(0, ge=0, description="Number of items to skip"),
    limit: int = Query(10, ge=1, le=100, description="Maximum number of items to return"),
    sort_by: str = Query("id", description="Field to sort by"),
    sort_order: SortOrder = Query(SortOrder.asc, description="Sort order")
):
    """
    Get all items with pagination and sorting
    
    - **skip**: Number of items to skip (for pagination)
    - **limit**: Maximum number of items to return
    - **sort_by**: Field to sort by
    - **sort_order**: Sort order (asc or desc)
    """
    items = list(items_db.values())
    
    # Simple sorting (in a real app, you'd use database sorting)
    if sort_by == "name":
        items.sort(key=lambda x: x.name, reverse=(sort_order == SortOrder.desc))
    elif sort_by == "price":
        items.sort(key=lambda x: x.price, reverse=(sort_order == SortOrder.desc))
    else:
        items.sort(key=lambda x: x.id, reverse=(sort_order == SortOrder.desc))
    
    return items[skip:skip + limit]

@app.get("/items/{item_id}", response_model=Item)
async def get_item(
    item_id: int = Path(..., gt=0, description="The ID of the item to get")
):
    """
    Get a specific item by ID
    
    - **item_id**: The ID of the item to retrieve
    """
    if item_id not in items_db:
        raise HTTPException(status_code=404, detail="Item not found")
    return items_db[item_id]

@app.post("/items", response_model=Item, status_code=201)
async def create_item(item: ItemCreate):
    """
    Create a new item
    
    - **item**: The item data to create
    """
    new_id = max(items_db.keys()) + 1 if items_db else 1
    new_item = Item(id=new_id, **item.dict())
    items_db[new_id] = new_item
    return new_item

@app.put("/items/{item_id}", response_model=Item)
async def update_item(
    item_id: int = Path(..., gt=0, description="The ID of the item to update"),
    item: ItemUpdate = ...
):
    """
    Update an existing item
    
    - **item_id**: The ID of the item to update
    - **item**: The updated item data
    """
    if item_id not in items_db:
        raise HTTPException(status_code=404, detail="Item not found")
    
    existing_item = items_db[item_id]
    update_data = item.dict(exclude_unset=True)
    
    for field, value in update_data.items():
        setattr(existing_item, field, value)
    
    return existing_item

@app.delete("/items/{item_id}")
async def delete_item(
    item_id: int = Path(..., gt=0, description="The ID of the item to delete")
):
    """
    Delete an item
    
    - **item_id**: The ID of the item to delete
    """
    if item_id not in items_db:
        raise HTTPException(status_code=404, detail="Item not found")
    
    del items_db[item_id]
    return {"message": f"Item {item_id} deleted successfully"}

@app.get("/items/search/{keyword}")
async def search_items(
    keyword: str = Path(..., min_length=1, description="Search keyword"),
    limit: int = Query(10, ge=1, le=50, description="Maximum number of results")
):
    """
    Search items by keyword
    
    - **keyword**: Search keyword to match against item names and descriptions
    - **limit**: Maximum number of results to return
    """
    results = []
    keyword_lower = keyword.lower()
    
    for item in items_db.values():
        if (keyword_lower in item.name.lower() or 
            (item.description and keyword_lower in item.description.lower())):
            results.append(item)
            if len(results) >= limit:
                break
    
    return {"results": results, "total": len(results)}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
