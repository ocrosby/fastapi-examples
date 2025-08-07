import asyncio
import aiohttp
import aiofiles
from fastapi import FastAPI, BackgroundTasks, HTTPException
from pydantic import BaseModel, HttpUrl
from typing import List, Dict, Optional
import time
import json
from datetime import datetime
import uvicorn

app = FastAPI(
    title="Async Operations Example",
    description="Demonstrating async/await patterns and concurrent operations",
    version="1.0.0"
)

# Pydantic models
class URLRequest(BaseModel):
    url: HttpUrl
    timeout: Optional[int] = 10

class URLResponse(BaseModel):
    url: str
    status_code: int
    response_time: float
    content_length: Optional[int] = None
    error: Optional[str] = None

class FileProcessRequest(BaseModel):
    filename: str
    content: str

class ConcurrentTaskResult(BaseModel):
    task_id: str
    status: str
    result: Optional[Dict] = None
    error: Optional[str] = None
    duration: float

# In-memory storage for demo
task_results: Dict[str, Dict] = {}

# Async utility functions
async def fetch_url(session: aiohttp.ClientSession, url: str, timeout: int = 10) -> URLResponse:
    """Fetch a single URL asynchronously"""
    start_time = time.time()
    try:
        async with session.get(url, timeout=aiohttp.ClientTimeout(total=timeout)) as response:
            content_length = response.headers.get('content-length')
            response_time = time.time() - start_time
            
            return URLResponse(
                url=url,
                status_code=response.status,
                response_time=response_time,
                content_length=int(content_length) if content_length else None
            )
    except asyncio.TimeoutError:
        return URLResponse(
            url=url,
            status_code=0,
            response_time=time.time() - start_time,
            error="Timeout"
        )
    except Exception as e:
        return URLResponse(
            url=url,
            status_code=0,
            response_time=time.time() - start_time,
            error=str(e)
        )

async def process_file_async(filename: str, content: str) -> Dict:
    """Process file content asynchronously"""
    # Simulate async file processing
    await asyncio.sleep(1)  # Simulate I/O operation
    
    # Write file asynchronously
    async with aiofiles.open(f"temp_{filename}", "w") as f:
        await f.write(content)
    
    # Process content
    word_count = len(content.split())
    char_count = len(content)
    line_count = len(content.split('\n'))
    
    return {
        "filename": filename,
        "word_count": word_count,
        "char_count": char_count,
        "line_count": line_count,
        "processed_at": datetime.now().isoformat()
    }

async def long_running_task(task_id: str, duration: int) -> Dict:
    """Simulate a long-running async task"""
    start_time = time.time()
    
    try:
        # Simulate work with multiple async operations
        for i in range(duration):
            await asyncio.sleep(1)
            # Update progress (in real app, you'd store this in database)
            task_results[task_id] = {
                "status": "running",
                "progress": (i + 1) / duration * 100,
                "current_step": f"Processing step {i + 1}/{duration}"
            }
        
        # Task completed
        result = {
            "task_id": task_id,
            "status": "completed",
            "result": {
                "message": "Task completed successfully",
                "steps_completed": duration,
                "total_duration": time.time() - start_time
            },
            "duration": time.time() - start_time
        }
        
        task_results[task_id] = result
        return result
        
    except Exception as e:
        error_result = {
            "task_id": task_id,
            "status": "failed",
            "error": str(e),
            "duration": time.time() - start_time
        }
        task_results[task_id] = error_result
        return error_result

# Endpoints
@app.get("/")
async def root():
    """Root endpoint"""
    return {"message": "Async Operations Example", "timestamp": datetime.now().isoformat()}

@app.post("/fetch-url", response_model=URLResponse)
async def fetch_single_url(request: URLRequest):
    """Fetch a single URL asynchronously"""
    async with aiohttp.ClientSession() as session:
        result = await fetch_url(session, str(request.url), request.timeout)
        return result

@app.post("/fetch-urls", response_model=List[URLResponse])
async def fetch_multiple_urls(requests: List[URLRequest]):
    """Fetch multiple URLs concurrently"""
    async with aiohttp.ClientSession() as session:
        tasks = [
            fetch_url(session, str(req.url), req.timeout)
            for req in requests
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Handle exceptions
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                processed_results.append(URLResponse(
                    url=str(requests[i].url),
                    status_code=0,
                    response_time=0,
                    error=str(result)
                ))
            else:
                processed_results.append(result)
        
        return processed_results

@app.post("/process-file")
async def process_file(request: FileProcessRequest):
    """Process file content asynchronously"""
    result = await process_file_async(request.filename, request.content)
    return result

@app.post("/process-files")
async def process_multiple_files(requests: List[FileProcessRequest]):
    """Process multiple files concurrently"""
    tasks = [
        process_file_async(req.filename, req.content)
        for req in requests
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # Handle exceptions
    processed_results = []
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            processed_results.append({
                "filename": requests[i].filename,
                "error": str(result)
            })
        else:
            processed_results.append(result)
    
    return {"results": processed_results, "total_processed": len(processed_results)}

@app.post("/start-long-task")
async def start_long_task(duration: int = 5, background_tasks: BackgroundTasks = None):
    """Start a long-running task in the background"""
    if duration > 60:
        raise HTTPException(status_code=400, detail="Duration cannot exceed 60 seconds")
    
    task_id = f"task_{int(time.time())}"
    
    # Initialize task status
    task_results[task_id] = {
        "status": "started",
        "progress": 0,
        "current_step": "Initializing..."
    }
    
    # Start the task in background
    background_tasks.add_task(long_running_task, task_id, duration)
    
    return {
        "task_id": task_id,
        "message": "Task started",
        "estimated_duration": duration,
        "status_url": f"/task-status/{task_id}"
    }

@app.get("/task-status/{task_id}")
async def get_task_status(task_id: str):
    """Get the status of a long-running task"""
    if task_id not in task_results:
        raise HTTPException(status_code=404, detail="Task not found")
    
    return task_results[task_id]

@app.get("/tasks")
async def list_all_tasks():
    """List all tasks and their statuses"""
    return {
        "tasks": task_results,
        "total_tasks": len(task_results)
    }

@app.delete("/tasks/{task_id}")
async def delete_task(task_id: str):
    """Delete a task from memory"""
    if task_id not in task_results:
        raise HTTPException(status_code=404, detail="Task not found")
    
    del task_results[task_id]
    return {"message": f"Task {task_id} deleted"}

@app.post("/concurrent-operations")
async def perform_concurrent_operations():
    """Demonstrate various concurrent async operations"""
    start_time = time.time()
    
    # Define multiple async operations
    async def operation_1():
        await asyncio.sleep(2)
        return {"operation": "1", "result": "Database query completed"}
    
    async def operation_2():
        await asyncio.sleep(1.5)
        return {"operation": "2", "result": "API call completed"}
    
    async def operation_3():
        await asyncio.sleep(1)
        return {"operation": "3", "result": "File processing completed"}
    
    async def operation_4():
        # Simulate HTTP request
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get("https://httpbin.org/delay/1") as response:
                    return {"operation": "4", "result": f"HTTP request completed with status {response.status}"}
            except:
                return {"operation": "4", "result": "HTTP request failed"}
    
    # Run all operations concurrently
    results = await asyncio.gather(
        operation_1(),
        operation_2(),
        operation_3(),
        operation_4(),
        return_exceptions=True
    )
    
    total_time = time.time() - start_time
    
    return {
        "message": "All concurrent operations completed",
        "results": results,
        "total_time": total_time,
        "operations_count": len(results)
    }

@app.get("/async-generator")
async def async_generator_example():
    """Demonstrate async generator pattern"""
    async def generate_data():
        for i in range(10):
            await asyncio.sleep(0.1)  # Simulate async operation
            yield {"item": i, "timestamp": datetime.now().isoformat()}
    
    # Collect all generated data
    data = []
    async for item in generate_data():
        data.append(item)
    
    return {
        "message": "Async generator completed",
        "data": data,
        "total_items": len(data)
    }

@app.post("/batch-process")
async def batch_process_items(items: List[str], batch_size: int = 3):
    """Process items in batches asynchronously"""
    async def process_item(item: str, delay: float = 0.5):
        await asyncio.sleep(delay)
        return {
            "item": item,
            "processed": True,
            "length": len(item),
            "uppercase": item.upper(),
            "processed_at": datetime.now().isoformat()
        }
    
    # Process items in batches
    results = []
    for i in range(0, len(items), batch_size):
        batch = items[i:i + batch_size]
        batch_tasks = [process_item(item) for item in batch]
        batch_results = await asyncio.gather(*batch_tasks)
        results.extend(batch_results)
        
        # Small delay between batches
        if i + batch_size < len(items):
            await asyncio.sleep(0.1)
    
    return {
        "message": "Batch processing completed",
        "results": results,
        "total_items": len(items),
        "batch_size": batch_size,
        "batches_processed": (len(items) + batch_size - 1) // batch_size
    }

@app.get("/async-context-manager")
async def async_context_manager_example():
    """Demonstrate async context manager usage"""
    class AsyncResource:
        def __init__(self, name: str):
            self.name = name
            self.is_open = False
        
        async def __aenter__(self):
            await asyncio.sleep(0.1)  # Simulate async setup
            self.is_open = True
            return self
        
        async def __aexit__(self, exc_type, exc_val, exc_tb):
            await asyncio.sleep(0.1)  # Simulate async cleanup
            self.is_open = False
        
        async def do_work(self):
            if not self.is_open:
                raise RuntimeError("Resource not open")
            await asyncio.sleep(0.5)
            return f"Work completed with {self.name}"
    
    results = []
    
    # Use multiple async context managers
    async with AsyncResource("Resource 1") as resource1:
        result1 = await resource1.do_work()
        results.append(result1)
    
    async with AsyncResource("Resource 2") as resource2:
        result2 = await resource2.do_work()
        results.append(result2)
    
    return {
        "message": "Async context managers completed",
        "results": results
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "async_operations": "enabled",
        "active_tasks": len(task_results),
        "timestamp": datetime.now().isoformat()
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
