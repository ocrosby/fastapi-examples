from fastapi import FastAPI, BackgroundTasks, HTTPException, Depends
from pydantic import BaseModel, EmailStr
from typing import List, Optional, Dict
import asyncio
import time
import json
import aiofiles
from datetime import datetime, timedelta
import uvicorn
from enum import Enum

app = FastAPI(
    title="Background Tasks Example",
    description="Demonstrating background task processing with FastAPI",
    version="1.0.0"
)

# Pydantic models
class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"

class Task(BaseModel):
    id: str
    name: str
    status: TaskStatus
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    result: Optional[Dict] = None
    error: Optional[str] = None

class EmailRequest(BaseModel):
    to_email: EmailStr
    subject: str
    message: str

class DataProcessRequest(BaseModel):
    data: List[Dict]
    process_type: str

class ReportRequest(BaseModel):
    report_type: str
    date_range: str
    format: str = "pdf"

# In-memory task storage (use Redis or database in production)
tasks_db: Dict[str, Task] = {}

# Utility functions
def generate_task_id() -> str:
    """Generate a unique task ID"""
    return f"task_{int(time.time() * 1000)}"

async def save_task_log(task_id: str, message: str):
    """Save task log to file"""
    log_entry = f"{datetime.now().isoformat()} - {task_id}: {message}\n"
    async with aiofiles.open("task_logs.txt", "a") as f:
        await f.write(log_entry)

async def update_task_status(task_id: str, status: TaskStatus, result: Optional[Dict] = None, error: Optional[str] = None):
    """Update task status in database"""
    if task_id in tasks_db:
        task = tasks_db[task_id]
        task.status = status
        
        if status == TaskStatus.RUNNING:
            task.started_at = datetime.now()
        elif status == TaskStatus.COMPLETED:
            task.completed_at = datetime.now()
            task.result = result
        elif status == TaskStatus.FAILED:
            task.completed_at = datetime.now()
            task.error = error
        
        await save_task_log(task_id, f"Status updated to {status}")

# Background task functions
async def send_email_background(task_id: str, to_email: str, subject: str, message: str):
    """Background task to send email"""
    try:
        await update_task_status(task_id, TaskStatus.RUNNING)
        await save_task_log(task_id, f"Starting email send to {to_email}")
        
        # Simulate email sending
        await asyncio.sleep(2)
        
        # Simulate potential failure
        if "error" in message.lower():
            raise Exception("Email sending failed")
        
        await save_task_log(task_id, f"Email sent successfully to {to_email}")
        await update_task_status(task_id, TaskStatus.COMPLETED, {
            "email_sent": True,
            "recipient": to_email,
            "subject": subject
        })
        
    except Exception as e:
        await save_task_log(task_id, f"Email sending failed: {str(e)}")
        await update_task_status(task_id, TaskStatus.FAILED, error=str(e))

async def process_data_background(task_id: str, data: List[Dict], process_type: str):
    """Background task to process data"""
    try:
        await update_task_status(task_id, TaskStatus.RUNNING)
        await save_task_log(task_id, f"Starting data processing: {process_type}")
        
        # Simulate data processing
        processed_items = 0
        for i, item in enumerate(data):
            # Simulate processing time
            await asyncio.sleep(0.1)
            processed_items += 1
            
            # Update progress every 10 items
            if processed_items % 10 == 0:
                await save_task_log(task_id, f"Processed {processed_items}/{len(data)} items")
        
        # Simulate different processing types
        if process_type == "aggregate":
            result = {"total_items": len(data), "processed_items": processed_items}
        elif process_type == "transform":
            result = {"transformed_items": processed_items, "data_type": "transformed"}
        else:
            result = {"processed_items": processed_items, "process_type": process_type}
        
        await save_task_log(task_id, f"Data processing completed: {processed_items} items")
        await update_task_status(task_id, TaskStatus.COMPLETED, result)
        
    except Exception as e:
        await save_task_log(task_id, f"Data processing failed: {str(e)}")
        await update_task_status(task_id, TaskStatus.FAILED, error=str(e))

async def generate_report_background(task_id: str, report_type: str, date_range: str, format: str):
    """Background task to generate report"""
    try:
        await update_task_status(task_id, TaskStatus.RUNNING)
        await save_task_log(task_id, f"Starting report generation: {report_type}")
        
        # Simulate report generation
        await asyncio.sleep(3)
        
        # Simulate different report types
        if report_type == "sales":
            result = {
                "report_type": "sales",
                "date_range": date_range,
                "format": format,
                "total_sales": 150000,
                "total_orders": 1250
            }
        elif report_type == "inventory":
            result = {
                "report_type": "inventory",
                "date_range": date_range,
                "format": format,
                "total_items": 5000,
                "low_stock_items": 45
            }
        else:
            result = {
                "report_type": report_type,
                "date_range": date_range,
                "format": format,
                "generated_at": datetime.now().isoformat()
            }
        
        await save_task_log(task_id, f"Report generated successfully: {report_type}")
        await update_task_status(task_id, TaskStatus.COMPLETED, result)
        
    except Exception as e:
        await save_task_log(task_id, f"Report generation failed: {str(e)}")
        await update_task_status(task_id, TaskStatus.FAILED, error=str(e))

async def long_running_task_background(task_id: str, duration: int):
    """Background task that runs for a specified duration"""
    try:
        await update_task_status(task_id, TaskStatus.RUNNING)
        await save_task_log(task_id, f"Starting long-running task for {duration} seconds")
        
        # Simulate long-running task
        for i in range(duration):
            await asyncio.sleep(1)
            await save_task_log(task_id, f"Progress: {i+1}/{duration} seconds")
        
        await save_task_log(task_id, "Long-running task completed successfully")
        await update_task_status(task_id, TaskStatus.COMPLETED, {
            "duration": duration,
            "completed_at": datetime.now().isoformat()
        })
        
    except Exception as e:
        await save_task_log(task_id, f"Long-running task failed: {str(e)}")
        await update_task_status(task_id, TaskStatus.FAILED, error=str(e))

# Endpoints
@app.post("/tasks/email", response_model=Task)
async def create_email_task(
    email_request: EmailRequest,
    background_tasks: BackgroundTasks
):
    """Create a background task to send email"""
    task_id = generate_task_id()
    
    # Create task record
    task = Task(
        id=task_id,
        name="Send Email",
        status=TaskStatus.PENDING,
        created_at=datetime.now()
    )
    tasks_db[task_id] = task
    
    # Add background task
    background_tasks.add_task(
        send_email_background,
        task_id,
        email_request.to_email,
        email_request.subject,
        email_request.message
    )
    
    await save_task_log(task_id, "Email task created")
    return task

@app.post("/tasks/process-data", response_model=Task)
async def create_data_process_task(
    data_request: DataProcessRequest,
    background_tasks: BackgroundTasks
):
    """Create a background task to process data"""
    task_id = generate_task_id()
    
    # Create task record
    task = Task(
        id=task_id,
        name=f"Process Data ({data_request.process_type})",
        status=TaskStatus.PENDING,
        created_at=datetime.now()
    )
    tasks_db[task_id] = task
    
    # Add background task
    background_tasks.add_task(
        process_data_background,
        task_id,
        data_request.data,
        data_request.process_type
    )
    
    await save_task_log(task_id, f"Data processing task created: {data_request.process_type}")
    return task

@app.post("/tasks/generate-report", response_model=Task)
async def create_report_task(
    report_request: ReportRequest,
    background_tasks: BackgroundTasks
):
    """Create a background task to generate report"""
    task_id = generate_task_id()
    
    # Create task record
    task = Task(
        id=task_id,
        name=f"Generate {report_request.report_type.title()} Report",
        status=TaskStatus.PENDING,
        created_at=datetime.now()
    )
    tasks_db[task_id] = task
    
    # Add background task
    background_tasks.add_task(
        generate_report_background,
        task_id,
        report_request.report_type,
        report_request.date_range,
        report_request.format
    )
    
    await save_task_log(task_id, f"Report generation task created: {report_request.report_type}")
    return task

@app.post("/tasks/long-running/{duration}", response_model=Task)
async def create_long_running_task(
    duration: int,
    background_tasks: BackgroundTasks
):
    """Create a long-running background task"""
    if duration < 1 or duration > 3600:  # Max 1 hour
        raise HTTPException(status_code=400, detail="Duration must be between 1 and 3600 seconds")
    
    task_id = generate_task_id()
    
    # Create task record
    task = Task(
        id=task_id,
        name=f"Long Running Task ({duration}s)",
        status=TaskStatus.PENDING,
        created_at=datetime.now()
    )
    tasks_db[task_id] = task
    
    # Add background task
    background_tasks.add_task(
        long_running_task_background,
        task_id,
        duration
    )
    
    await save_task_log(task_id, f"Long-running task created: {duration} seconds")
    return task

@app.get("/tasks", response_model=List[Task])
async def list_tasks():
    """List all tasks"""
    return list(tasks_db.values())

@app.get("/tasks/{task_id}", response_model=Task)
async def get_task(task_id: str):
    """Get a specific task by ID"""
    if task_id not in tasks_db:
        raise HTTPException(status_code=404, detail="Task not found")
    return tasks_db[task_id]

@app.get("/tasks/{task_id}/status")
async def get_task_status(task_id: str):
    """Get task status and progress"""
    if task_id not in tasks_db:
        raise HTTPException(status_code=404, detail="Task not found")
    
    task = tasks_db[task_id]
    
    # Calculate progress for running tasks
    progress = None
    if task.status == TaskStatus.RUNNING and task.started_at:
        elapsed = datetime.now() - task.started_at
        # Estimate progress based on task type
        if "Long Running Task" in task.name:
            try:
                duration = int(task.name.split("(")[1].split("s")[0])
                progress = min(100, (elapsed.total_seconds() / duration) * 100)
            except:
                progress = None
    
    return {
        "task_id": task_id,
        "status": task.status,
        "progress": progress,
        "created_at": task.created_at,
        "started_at": task.started_at,
        "completed_at": task.completed_at,
        "result": task.result,
        "error": task.error
    }

@app.delete("/tasks/{task_id}")
async def cancel_task(task_id: str):
    """Cancel a task (if possible)"""
    if task_id not in tasks_db:
        raise HTTPException(status_code=404, detail="Task not found")
    
    task = tasks_db[task_id]
    if task.status in [TaskStatus.COMPLETED, TaskStatus.FAILED]:
        raise HTTPException(status_code=400, detail="Cannot cancel completed or failed task")
    
    # In a real implementation, you would cancel the actual task
    # For this example, we'll just mark it as failed
    task.status = TaskStatus.FAILED
    task.completed_at = datetime.now()
    task.error = "Task cancelled by user"
    
    await save_task_log(task_id, "Task cancelled by user")
    return {"message": f"Task {task_id} cancelled"}

@app.get("/tasks/stats")
async def get_task_stats():
    """Get task statistics"""
    total_tasks = len(tasks_db)
    status_counts = {}
    
    for task in tasks_db.values():
        status = task.status.value
        status_counts[status] = status_counts.get(status, 0) + 1
    
    return {
        "total_tasks": total_tasks,
        "status_counts": status_counts,
        "recent_tasks": list(tasks_db.values())[-5:]  # Last 5 tasks
    }

@app.get("/tasks/logs/{task_id}")
async def get_task_logs(task_id: str, limit: int = 50):
    """Get logs for a specific task"""
    if task_id not in tasks_db:
        raise HTTPException(status_code=404, detail="Task not found")
    
    try:
        async with aiofiles.open("task_logs.txt", "r") as f:
            content = await f.read()
        
        # Filter logs for this task
        logs = []
        for line in content.split("\n"):
            if line.strip() and task_id in line:
                logs.append(line.strip())
        
        # Return last N logs
        return {"task_id": task_id, "logs": logs[-limit:]}
    
    except FileNotFoundError:
        return {"task_id": task_id, "logs": []}

# Health check
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "active_tasks": len([t for t in tasks_db.values() if t.status == TaskStatus.RUNNING]),
        "total_tasks": len(tasks_db)
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
