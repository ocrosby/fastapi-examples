import pytest
from fastapi.testclient import TestClient
from main import app

@pytest.fixture
def client():
    """Test client fixture"""
    return TestClient(app)

@pytest.fixture
def test_items():
    """Sample test items"""
    return [
        {
            "name": "Test Item 1",
            "description": "First test item",
            "price": 100.0,
            "is_available": True
        },
        {
            "name": "Test Item 2",
            "description": "Second test item",
            "price": 200.0,
            "is_available": False
        }
    ]

@pytest.fixture
def created_item_ids(client, test_items):
    """Create test items and return their IDs"""
    item_ids = []
    for item in test_items:
        response = client.post("/items/", json=item)
        if response.status_code == 201:
            item_ids.append(response.json()["id"])
    
    yield item_ids
    
    # Cleanup: delete created items
    for item_id in item_ids:
        client.delete(f"/items/{item_id}")

@pytest.fixture(scope="session")
def test_app():
    """Test app fixture with session scope"""
    return app

@pytest.fixture(autouse=True)
def reset_database():
    """Reset database state before each test"""
    # Reset the in-memory database to initial state
    from main import items_db
    items_db.clear()
    items_db.update({
        1: {"id": 1, "name": "Laptop", "description": "High-performance laptop", "price": 999.99, "is_available": True},
        2: {"id": 2, "name": "Mouse", "description": "Wireless mouse", "price": 29.99, "is_available": True},
        3: {"id": 3, "name": "Keyboard", "description": "Mechanical keyboard", "price": 149.99, "is_available": False},
    })
    yield
