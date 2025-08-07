# Testing Example

This example demonstrates comprehensive testing strategies for FastAPI applications, including unit tests, integration tests, and best practices.

## Features Demonstrated

- **Unit Testing**: Testing individual functions and components
- **Integration Testing**: Testing complete API endpoints
- **Test Fixtures**: Reusable test data and setup
- **Parametrized Tests**: Testing multiple scenarios efficiently
- **Mock Testing**: Testing with mocked dependencies
- **Performance Testing**: Testing response times
- **Edge Case Testing**: Testing boundary conditions
- **Test Coverage**: Ensuring comprehensive test coverage

## Test Structure

### Test Files
- `test_main.py` - Main test file with comprehensive tests
- `conftest.py` - Pytest configuration and fixtures
- `main.py` - FastAPI application being tested

### Test Categories

#### Unit Tests
- Testing individual functions
- Testing utility functions
- Testing data validation

#### Integration Tests
- Testing complete API endpoints
- Testing request/response cycles
- Testing database operations

#### Performance Tests
- Response time testing
- Load testing considerations
- Performance benchmarks

#### Edge Case Tests
- Invalid input handling
- Boundary condition testing
- Error condition testing

## Running Tests

### Basic Test Execution
```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test file
pytest test_main.py

# Run specific test class
pytest test_main.py::TestItemsEndpoints

# Run specific test method
pytest test_main.py::TestItemsEndpoints::test_create_item
```

### Test Coverage
```bash
# Run tests with coverage report
pytest --cov=main --cov-report=html

# Run tests with coverage report in terminal
pytest --cov=main --cov-report=term-missing
```

### Test Discovery
```bash
# List all tests without running them
pytest --collect-only

# Show test names
pytest --collect-only -q
```

## Test Examples

### Basic Endpoint Test
```python
def test_get_items(test_client):
    """Test GET /items/ endpoint"""
    response = test_client.get("/items/")
    assert response.status_code == 200
    items = response.json()
    assert isinstance(items, list)
    assert len(items) > 0
```

### Test with Fixtures
```python
def test_create_item(test_client, sample_item):
    """Test POST /items/ endpoint"""
    response = test_client.post("/items/", json=sample_item)
    assert response.status_code == 201
    created_item = response.json()
    assert created_item["name"] == sample_item["name"]
```

### Parametrized Test
```python
@pytest.mark.parametrize("item_id,expected_status", [
    (1, 200),
    (2, 200),
    (999, 404),
])
def test_get_item_parametrized(test_client, item_id, expected_status):
    response = test_client.get(f"/items/{item_id}")
    assert response.status_code == expected_status
```

### Test with Mocks
```python
def test_get_item_with_mock_db(test_client, monkeypatch):
    """Test getting item with mocked database"""
    mock_items = {1: {"id": 1, "name": "Mock Item"}}
    monkeypatch.setattr("main.items_db", mock_items)
    
    response = test_client.get("/items/1")
    assert response.status_code == 200
    assert response.json()["name"] == "Mock Item"
```

## Test Fixtures

### Client Fixture
```python
@pytest.fixture
def test_client():
    """Test client fixture"""
    return TestClient(app)
```

### Data Fixtures
```python
@pytest.fixture
def sample_item():
    """Sample item for testing"""
    return {
        "name": "Test Item",
        "description": "A test item",
        "price": 99.99,
        "is_available": True
    }
```

### Database Fixtures
```python
@pytest.fixture(autouse=True)
def reset_database():
    """Reset database state before each test"""
    # Reset to initial state
    yield
```

## Test Categories Explained

### Unit Tests
Unit tests focus on testing individual functions or methods in isolation. They should be:
- Fast and lightweight
- Independent of external dependencies
- Focused on a single piece of functionality

### Integration Tests
Integration tests verify that different parts of the application work together correctly:
- Test complete API endpoints
- Verify request/response cycles
- Test database interactions

### Performance Tests
Performance tests ensure the application meets performance requirements:
- Response time testing
- Load testing
- Resource usage monitoring

### Edge Case Tests
Edge case tests verify the application handles unusual inputs correctly:
- Invalid data handling
- Boundary conditions
- Error scenarios

## Best Practices

### Test Organization
- Group related tests in classes
- Use descriptive test names
- Keep tests independent

### Test Data Management
- Use fixtures for reusable test data
- Clean up after tests
- Use realistic test data

### Assertions
- Use specific assertions
- Test both positive and negative cases
- Verify response structure and content

### Error Testing
- Test error conditions
- Verify error messages
- Test HTTP status codes

## Running Tests in CI/CD

### GitHub Actions Example
```yaml
name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v2
    - name: Set up Python
      uses: actions/setup-python@v2
      with:
        python-version: 3.9
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
    - name: Run tests
      run: |
        pytest --cov=main --cov-report=xml
    - name: Upload coverage
      uses: codecov/codecov-action@v1
```

### Local Development
```bash
# Install test dependencies
pip install -r requirements.txt

# Run tests
pytest

# Run tests with coverage
pytest --cov=main --cov-report=html

# Run tests in watch mode (requires pytest-watch)
ptw
```

## Test Configuration

### pytest.ini
```ini
[tool:pytest]
testpaths = .
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts = -v --tb=short
```

### Coverage Configuration
```ini
[coverage:run]
source = main
omit = 
    */tests/*
    */test_*

[coverage:report]
exclude_lines =
    pragma: no cover
    def __repr__
    raise AssertionError
```

## Key Learning Points

1. **Test Structure**: Organizing tests effectively
2. **Fixtures**: Reusable test setup and data
3. **Parametrized Tests**: Efficient testing of multiple scenarios
4. **Mock Testing**: Testing with controlled dependencies
5. **Coverage**: Ensuring comprehensive test coverage
6. **Performance Testing**: Testing response times and performance
7. **Edge Cases**: Testing boundary conditions and error scenarios

## Next Steps

After understanding this testing example, explore:
- [Database Example](../databases/) - Add database testing
- [Authentication Example](../authentication/) - Test protected endpoints
- [Background Tasks Example](../background-tasks/) - Test async operations
- [Error Handling Example](../error-handling/) - Test error scenarios
