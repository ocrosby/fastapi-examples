import pytest
from fastapi.testclient import TestClient
from fastapi import HTTPException
import json
from main import app

# Test client
client = TestClient(app)

# Test data
test_item = {
    "name": "Test Item",
    "description": "A test item for testing",
    "price": 99.99,
    "is_available": True
}

test_item_update = {
    "name": "Updated Test Item",
    "price": 149.99
}

# Fixtures
@pytest.fixture
def test_client():
    """Test client fixture"""
    return TestClient(app)

@pytest.fixture
def sample_item():
    """Sample item for testing"""
    return test_item.copy()

@pytest.fixture
def sample_item_update():
    """Sample item update for testing"""
    return test_item_update.copy()

# Unit tests for utility functions
def test_get_items_db():
    """Test the get_items_db dependency"""
    from main import get_items_db
    items_db = get_items_db()
    assert isinstance(items_db, dict)
    assert len(items_db) > 0

# Integration tests
class TestRootEndpoint:
    """Test the root endpoint"""
    
    def test_root_endpoint(self, test_client):
        """Test GET / endpoint"""
        response = test_client.get("/")
        assert response.status_code == 200
        assert response.json() == {"message": "Hello World"}

class TestHealthEndpoint:
    """Test the health check endpoint"""
    
    def test_health_check(self, test_client):
        """Test GET /health endpoint"""
        response = test_client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "items_count" in data
        assert data["status"] == "healthy"
        assert isinstance(data["items_count"], int)

class TestItemsEndpoints:
    """Test the items endpoints"""
    
    def test_get_items(self, test_client):
        """Test GET /items/ endpoint"""
        response = test_client.get("/items/")
        assert response.status_code == 200
        items = response.json()
        assert isinstance(items, list)
        assert len(items) > 0
        
        # Check item structure
        if items:
            item = items[0]
            assert "id" in item
            assert "name" in item
            assert "price" in item
            assert "is_available" in item
    
    def test_get_items_with_pagination(self, test_client):
        """Test GET /items/ with pagination parameters"""
        response = test_client.get("/items/?skip=0&limit=2")
        assert response.status_code == 200
        items = response.json()
        assert len(items) <= 2
    
    def test_get_item_by_id(self, test_client):
        """Test GET /items/{item_id} endpoint"""
        # Test existing item
        response = test_client.get("/items/1")
        assert response.status_code == 200
        item = response.json()
        assert item["id"] == 1
        assert "name" in item
        
        # Test non-existing item
        response = test_client.get("/items/999")
        assert response.status_code == 404
        assert "Item not found" in response.json()["detail"]
    
    def test_create_item(self, test_client, sample_item):
        """Test POST /items/ endpoint"""
        response = test_client.post("/items/", json=sample_item)
        assert response.status_code == 201
        created_item = response.json()
        
        # Check response structure
        assert "id" in created_item
        assert created_item["name"] == sample_item["name"]
        assert created_item["price"] == sample_item["price"]
        assert created_item["is_available"] == sample_item["is_available"]
        
        # Verify item was actually created
        item_id = created_item["id"]
        get_response = test_client.get(f"/items/{item_id}")
        assert get_response.status_code == 200
        assert get_response.json()["name"] == sample_item["name"]
    
    def test_create_item_invalid_data(self, test_client):
        """Test POST /items/ with invalid data"""
        invalid_item = {
            "name": "",  # Empty name
            "price": -10  # Negative price
        }
        response = test_client.post("/items/", json=invalid_item)
        assert response.status_code == 422  # Validation error
    
    def test_update_item(self, test_client, sample_item_update):
        """Test PUT /items/{item_id} endpoint"""
        # First create an item
        create_response = test_client.post("/items/", json=test_item)
        item_id = create_response.json()["id"]
        
        # Update the item
        response = test_client.put(f"/items/{item_id}", json=sample_item_update)
        assert response.status_code == 200
        updated_item = response.json()
        
        # Check that fields were updated
        assert updated_item["name"] == sample_item_update["name"]
        assert updated_item["price"] == sample_item_update["price"]
        
        # Check that other fields remain unchanged
        assert updated_item["description"] == test_item["description"]
    
    def test_update_nonexistent_item(self, test_client, sample_item_update):
        """Test PUT /items/{item_id} with non-existing item"""
        response = test_client.put("/items/999", json=sample_item_update)
        assert response.status_code == 404
        assert "Item not found" in response.json()["detail"]
    
    def test_delete_item(self, test_client):
        """Test DELETE /items/{item_id} endpoint"""
        # First create an item
        create_response = test_client.post("/items/", json=test_item)
        item_id = create_response.json()["id"]
        
        # Delete the item
        response = test_client.delete(f"/items/{item_id}")
        assert response.status_code == 200
        assert "deleted successfully" in response.json()["message"]
        
        # Verify item was actually deleted
        get_response = test_client.get(f"/items/{item_id}")
        assert get_response.status_code == 404
    
    def test_delete_nonexistent_item(self, test_client):
        """Test DELETE /items/{item_id} with non-existing item"""
        response = test_client.delete("/items/999")
        assert response.status_code == 404
        assert "Item not found" in response.json()["detail"]

class TestSearchEndpoint:
    """Test the search endpoint"""
    
    def test_search_items(self, test_client):
        """Test GET /items/search/{keyword} endpoint"""
        response = test_client.get("/items/search/laptop")
        assert response.status_code == 200
        data = response.json()
        assert "results" in data
        assert "total" in data
        assert isinstance(data["results"], list)
        assert isinstance(data["total"], int)
    
    def test_search_items_with_limit(self, test_client):
        """Test search with limit parameter"""
        response = test_client.get("/items/search/laptop?limit=1")
        assert response.status_code == 200
        data = response.json()
        assert len(data["results"]) <= 1
    
    def test_search_no_results(self, test_client):
        """Test search with no matching results"""
        response = test_client.get("/items/search/nonexistentitem")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert len(data["results"]) == 0

# Performance tests
class TestPerformance:
    """Performance-related tests"""
    
    def test_get_items_performance(self, test_client):
        """Test that getting items is reasonably fast"""
        import time
        start_time = time.time()
        response = test_client.get("/items/")
        end_time = time.time()
        
        assert response.status_code == 200
        # Should complete within 1 second
        assert end_time - start_time < 1.0

# Edge case tests
class TestEdgeCases:
    """Test edge cases and error conditions"""
    
    def test_large_skip_parameter(self, test_client):
        """Test with very large skip parameter"""
        response = test_client.get("/items/?skip=10000")
        assert response.status_code == 200
        items = response.json()
        assert len(items) == 0
    
    def test_negative_skip_parameter(self, test_client):
        """Test with negative skip parameter"""
        response = test_client.get("/items/?skip=-1")
        assert response.status_code == 200
        # Should handle negative skip gracefully
    
    def test_zero_limit_parameter(self, test_client):
        """Test with zero limit parameter"""
        response = test_client.get("/items/?limit=0")
        assert response.status_code == 200
        items = response.json()
        assert len(items) == 0
    
    def test_very_large_limit_parameter(self, test_client):
        """Test with very large limit parameter"""
        response = test_client.get("/items/?limit=10000")
        assert response.status_code == 200
        items = response.json()
        # Should return all items, not more than available

# Mock tests
class TestWithMocks:
    """Tests using mocks"""
    
    def test_get_item_with_mock_db(self, test_client, monkeypatch):
        """Test getting item with mocked database"""
        # Mock the items_db
        mock_items = {
            1: {"id": 1, "name": "Mock Item", "price": 100.0, "is_available": True}
        }
        
        def mock_get_items_db():
            return mock_items
        
        monkeypatch.setattr("main.items_db", mock_items)
        
        response = test_client.get("/items/1")
        assert response.status_code == 200
        item = response.json()
        assert item["name"] == "Mock Item"

# Parametrized tests
@pytest.mark.parametrize("item_id,expected_status", [
    (1, 200),
    (2, 200),
    (3, 200),
    (999, 404),
    (-1, 404),
])
def test_get_item_parametrized(test_client, item_id, expected_status):
    """Parametrized test for getting items"""
    response = test_client.get(f"/items/{item_id}")
    assert response.status_code == expected_status

@pytest.mark.parametrize("keyword,expected_min_results", [
    ("laptop", 1),
    ("mouse", 1),
    ("keyboard", 1),
    ("nonexistent", 0),
])
def test_search_parametrized(test_client, keyword, expected_min_results):
    """Parametrized test for search functionality"""
    response = test_client.get(f"/items/search/{keyword}")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= expected_min_results

# Async tests
@pytest.mark.asyncio
async def test_async_endpoint():
    """Test async endpoint behavior"""
    from main import root
    result = await root()
    assert result == {"message": "Hello World"}

# Test coverage
def test_coverage():
    """Test that all endpoints are covered"""
    # This is a simple coverage check
    # In a real project, you'd use pytest-cov
    endpoints = [
        ("GET", "/"),
        ("GET", "/health"),
        ("GET", "/items/"),
        ("GET", "/items/1"),
        ("POST", "/items/"),
        ("PUT", "/items/1"),
        ("DELETE", "/items/1"),
        ("GET", "/items/search/test"),
    ]
    
    for method, path in endpoints:
        if method == "GET":
            response = client.get(path)
        elif method == "POST":
            response = client.post(path, json=test_item)
        elif method == "PUT":
            response = client.put(path, json=test_item_update)
        elif method == "DELETE":
            response = client.delete(path)
        
        # Should not return 500 (internal server error)
        assert response.status_code != 500

if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])
