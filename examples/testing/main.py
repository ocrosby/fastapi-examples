from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional
import uvicorn

app = FastAPI(
    title="Testing Example",
    description="FastAPI application for testing demonstration",
    version="1.0.0"
)

# Pydantic models
class Item(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    price: float
    is_available: bool = True

class ItemCreate(BaseModel):
    name: str
    description: Optional[str] = None
    price: float
    is_available: bool = True

class ItemUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    is_available: Optional[bool] = None

# In-memory storage
items_db = {
    1: Item(id=1, name="Laptop", description="High-performance laptop", price=999.99, is_available=True),
    2: Item(id=2, name="Mouse", description="Wireless mouse", price=29.99, is_available=True),
    3: Item(id=3, name="Keyboard", description="Mechanical keyboard", price=149.99, is_available=False),
}

# Dependencies
def get_items_db():
    return items_db

# Endpoints
@app.get("/")
async def root():
    """Root endpoint"""
    return {"message": "Hello World"}

@app.get("/items/", response_model=List[Item])
async def get_items(skip: int = 0, limit: int = 100):
    """Get all items with pagination"""
    items = list(items_db.values())
    return items[skip:skip + limit]

@app.get("/items/{item_id}", response_model=Item)
async def get_item(item_id: int):
    """Get a specific item by ID"""
    if item_id not in items_db:
        raise HTTPException(status_code=404, detail="Item not found")
    return items_db[item_id]

@app.post("/items/", response_model=Item, status_code=201)
async def create_item(item: ItemCreate):
    """Create a new item"""
    new_id = max(items_db.keys()) + 1 if items_db else 1
    new_item = Item(id=new_id, **item.dict())
    items_db[new_id] = new_item
    return new_item

@app.put("/items/{item_id}", response_model=Item)
async def update_item(item_id: int, item_update: ItemUpdate):
    """Update an existing item"""
    if item_id not in items_db:
        raise HTTPException(status_code=404, detail="Item not found")
    
    existing_item = items_db[item_id]
    update_data = item_update.dict(exclude_unset=True)
    
    for field, value in update_data.items():
        setattr(existing_item, field, value)
    
    return existing_item

@app.delete("/items/{item_id}")
async def delete_item(item_id: int):
    """Delete an item"""
    if item_id not in items_db:
        raise HTTPException(status_code=404, detail="Item not found")
    
    del items_db[item_id]
    return {"message": f"Item {item_id} deleted successfully"}

@app.get("/items/search/{keyword}")
async def search_items(keyword: str, limit: int = 10):
    """Search items by keyword"""
    results = []
    keyword_lower = keyword.lower()
    
    for item in items_db.values():
        if (keyword_lower in item.name.lower() or 
            (item.description and keyword_lower in item.description.lower())):
            results.append(item)
            if len(results) >= limit:
                break
    
    return {"results": results, "total": len(results)}

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "items_count": len(items_db)}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
