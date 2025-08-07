from fastapi import FastAPI, File, UploadFile, HTTPException, Form, BackgroundTasks
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from typing import List, Optional
from pydantic import BaseModel
import os
import shutil
import uuid
from datetime import datetime
import aiofiles
from PIL import Image
import magic
import uvicorn
from pathlib import Path

app = FastAPI(
    title="File Uploads Example",
    description="File upload handling with validation and processing",
    version="1.0.0"
)

# Configuration
UPLOAD_DIR = "uploads"
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".pdf", ".txt", ".doc", ".docx"}
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif"}

# Create upload directory
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(os.path.join(UPLOAD_DIR, "images"), exist_ok=True)
os.makedirs(os.path.join(UPLOAD_DIR, "documents"), exist_ok=True)
os.makedirs(os.path.join(UPLOAD_DIR, "temp"), exist_ok=True)

# Mount static files
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

# Pydantic models
class FileInfo(BaseModel):
    filename: str
    size: int
    content_type: str
    upload_time: datetime
    file_path: str
    thumbnail_path: Optional[str] = None

class UploadResponse(BaseModel):
    message: str
    files: List[FileInfo]
    total_size: int

class FileValidationError(BaseModel):
    filename: str
    error: str

# Utility functions
def get_file_extension(filename: str) -> str:
    return Path(filename).suffix.lower()

def is_allowed_file(filename: str) -> bool:
    return get_file_extension(filename) in ALLOWED_EXTENSIONS

def is_image_file(filename: str) -> bool:
    return get_file_extension(filename) in ALLOWED_IMAGE_EXTENSIONS

def get_file_size_mb(size_bytes: int) -> float:
    return size_bytes / (1024 * 1024)

async def save_upload_file(upload_file: UploadFile, destination: str) -> str:
    """Save uploaded file to destination"""
    try:
        with open(destination, "wb") as buffer:
            shutil.copyfileobj(upload_file.file, buffer)
        return destination
    finally:
        upload_file.file.close()

async def create_thumbnail(image_path: str, thumbnail_path: str, size: tuple = (150, 150)):
    """Create thumbnail for image"""
    try:
        with Image.open(image_path) as img:
            img.thumbnail(size)
            img.save(thumbnail_path, "JPEG", quality=85)
        return thumbnail_path
    except Exception as e:
        print(f"Error creating thumbnail: {e}")
        return None

def validate_file(file: UploadFile) -> Optional[str]:
    """Validate uploaded file"""
    # Check file size
    if file.size and file.size > MAX_FILE_SIZE:
        return f"File size ({get_file_size_mb(file.size):.2f}MB) exceeds maximum allowed size (10MB)"
    
    # Check file extension
    if not is_allowed_file(file.filename):
        return f"File type '{get_file_extension(file.filename)}' is not allowed"
    
    # Check if filename is provided
    if not file.filename:
        return "No filename provided"
    
    return None

async def process_uploaded_file(file: UploadFile, category: str = "general") -> FileInfo:
    """Process and save uploaded file"""
    # Validate file
    validation_error = validate_file(file)
    if validation_error:
        raise HTTPException(status_code=400, detail=validation_error)
    
    # Generate unique filename
    file_extension = get_file_extension(file.filename)
    unique_filename = f"{uuid.uuid4()}{file_extension}"
    
    # Determine save directory based on file type
    if is_image_file(file.filename):
        save_dir = os.path.join(UPLOAD_DIR, "images")
        category = "images"
    else:
        save_dir = os.path.join(UPLOAD_DIR, "documents")
        category = "documents"
    
    # Create category directory if it doesn't exist
    os.makedirs(save_dir, exist_ok=True)
    
    # Save file
    file_path = os.path.join(save_dir, unique_filename)
    await save_upload_file(file, file_path)
    
    # Create thumbnail for images
    thumbnail_path = None
    if is_image_file(file.filename):
        thumbnail_filename = f"thumb_{unique_filename}"
        thumbnail_path = os.path.join(save_dir, thumbnail_filename)
        await create_thumbnail(file_path, thumbnail_path)
    
    return FileInfo(
        filename=file.filename,
        size=file.size or 0,
        content_type=file.content_type or "application/octet-stream",
        upload_time=datetime.now(),
        file_path=f"/uploads/{category}/{unique_filename}",
        thumbnail_path=f"/uploads/{category}/thumb_{unique_filename}" if thumbnail_path else None
    )

# HTML page for testing file uploads
@app.get("/", response_class=HTMLResponse)
async def get():
    return """
    <!DOCTYPE html>
    <html>
        <head>
            <title>File Upload Example</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; }
                .container { max-width: 800px; margin: 0 auto; }
                .upload-section { border: 2px dashed #ccc; padding: 20px; margin: 20px 0; }
                .upload-section.dragover { border-color: #007bff; background: #f8f9fa; }
                .file-input { margin: 10px 0; }
                .progress { width: 100%; height: 20px; background: #f0f0f0; border-radius: 10px; overflow: hidden; }
                .progress-bar { height: 100%; background: #007bff; width: 0%; transition: width 0.3s; }
                .file-list { margin: 20px 0; }
                .file-item { padding: 10px; border: 1px solid #ddd; margin: 5px 0; border-radius: 5px; }
                .thumbnail { max-width: 100px; max-height: 100px; margin: 10px; }
                .error { color: red; }
                .success { color: green; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>File Upload Example</h1>
                
                <h2>Single File Upload</h2>
                <form id="singleUploadForm" enctype="multipart/form-data">
                    <input type="file" name="file" id="singleFile" required>
                    <button type="submit">Upload Single File</button>
                </form>
                
                <h2>Multiple Files Upload</h2>
                <form id="multipleUploadForm" enctype="multipart/form-data">
                    <input type="file" name="files" id="multipleFiles" multiple required>
                    <button type="submit">Upload Multiple Files</button>
                </form>
                
                <h2>Drag & Drop Upload</h2>
                <div id="dropZone" class="upload-section">
                    <p>Drag and drop files here or click to select</p>
                    <input type="file" id="dragDropFile" multiple style="display: none;">
                </div>
                
                <h2>Uploaded Files</h2>
                <div id="fileList" class="file-list"></div>
            </div>
            
            <script>
                // Single file upload
                document.getElementById('singleUploadForm').addEventListener('submit', async (e) => {
                    e.preventDefault();
                    const formData = new FormData();
                    const file = document.getElementById('singleFile').files[0];
                    formData.append('file', file);
                    
                    try {
                        const response = await fetch('/upload/single', {
                            method: 'POST',
                            body: formData
                        });
                        const result = await response.json();
                        displayUploadResult(result);
                    } catch (error) {
                        console.error('Upload error:', error);
                    }
                });
                
                // Multiple files upload
                document.getElementById('multipleUploadForm').addEventListener('submit', async (e) => {
                    e.preventDefault();
                    const formData = new FormData();
                    const files = document.getElementById('multipleFiles').files;
                    
                    for (let file of files) {
                        formData.append('files', file);
                    }
                    
                    try {
                        const response = await fetch('/upload/multiple', {
                            method: 'POST',
                            body: formData
                        });
                        const result = await response.json();
                        displayUploadResult(result);
                    } catch (error) {
                        console.error('Upload error:', error);
                    }
                });
                
                // Drag and drop
                const dropZone = document.getElementById('dropZone');
                const dragDropFile = document.getElementById('dragDropFile');
                
                dropZone.addEventListener('click', () => dragDropFile.click());
                
                dropZone.addEventListener('dragover', (e) => {
                    e.preventDefault();
                    dropZone.classList.add('dragover');
                });
                
                dropZone.addEventListener('dragleave', () => {
                    dropZone.classList.remove('dragover');
                });
                
                dropZone.addEventListener('drop', async (e) => {
                    e.preventDefault();
                    dropZone.classList.remove('dragover');
                    
                    const files = e.dataTransfer.files;
                    const formData = new FormData();
                    
                    for (let file of files) {
                        formData.append('files', file);
                    }
                    
                    try {
                        const response = await fetch('/upload/multiple', {
                            method: 'POST',
                            body: formData
                        });
                        const result = await response.json();
                        displayUploadResult(result);
                    } catch (error) {
                        console.error('Upload error:', error);
                    }
                });
                
                function displayUploadResult(result) {
                    const fileList = document.getElementById('fileList');
                    const div = document.createElement('div');
                    div.className = 'file-item success';
                    div.innerHTML = `
                        <h3>Upload Successful!</h3>
                        <p>Message: ${result.message}</p>
                        <p>Total Size: ${(result.total_size / 1024 / 1024).toFixed(2)} MB</p>
                        <h4>Files:</h4>
                        ${result.files.map(file => `
                            <div>
                                <strong>${file.filename}</strong> (${(file.size / 1024 / 1024).toFixed(2)} MB)
                                ${file.thumbnail_path ? `<br><img src="${file.thumbnail_path}" class="thumbnail">` : ''}
                                <br><a href="${file.file_path}" target="_blank">View File</a>
                            </div>
                        `).join('')}
                    `;
                    fileList.appendChild(div);
                }
                
                // Load existing files
                async function loadExistingFiles() {
                    try {
                        const response = await fetch('/files');
                        const files = await response.json();
                        const fileList = document.getElementById('fileList');
                        
                        if (files.length > 0) {
                            const div = document.createElement('div');
                            div.innerHTML = '<h3>Existing Files:</h3>';
                            files.forEach(file => {
                                div.innerHTML += `
                                    <div class="file-item">
                                        <strong>${file.filename}</strong> (${(file.size / 1024 / 1024).toFixed(2)} MB)
                                        ${file.thumbnail_path ? `<br><img src="${file.thumbnail_path}" class="thumbnail">` : ''}
                                        <br><a href="${file.file_path}" target="_blank">View File</a>
                                    </div>
                                `;
                            });
                            fileList.appendChild(div);
                        }
                    } catch (error) {
                        console.error('Error loading files:', error);
                    }
                }
                
                // Load files on page load
                loadExistingFiles();
            </script>
        </body>
    </html>
    """

# File upload endpoints
@app.post("/upload/single", response_model=UploadResponse)
async def upload_single_file(file: UploadFile = File(...)):
    """Upload a single file"""
    file_info = await process_uploaded_file(file)
    
    return UploadResponse(
        message="File uploaded successfully",
        files=[file_info],
        total_size=file_info.size
    )

@app.post("/upload/multiple", response_model=UploadResponse)
async def upload_multiple_files(files: List[UploadFile] = File(...)):
    """Upload multiple files"""
    uploaded_files = []
    total_size = 0
    
    for file in files:
        try:
            file_info = await process_uploaded_file(file)
            uploaded_files.append(file_info)
            total_size += file_info.size
        except HTTPException as e:
            # Continue with other files even if one fails
            uploaded_files.append(FileInfo(
                filename=file.filename or "unknown",
                size=0,
                content_type=file.content_type or "application/octet-stream",
                upload_time=datetime.now(),
                file_path="",
                error=e.detail
            ))
    
    return UploadResponse(
        message=f"Uploaded {len(uploaded_files)} files",
        files=uploaded_files,
        total_size=total_size
    )

@app.post("/upload/with-metadata")
async def upload_with_metadata(
    file: UploadFile = File(...),
    description: str = Form(None),
    category: str = Form("general"),
    tags: str = Form(None)
):
    """Upload file with additional metadata"""
    file_info = await process_uploaded_file(file, category)
    
    # In a real application, you would save metadata to database
    metadata = {
        "description": description,
        "category": category,
        "tags": tags.split(",") if tags else [],
        "file_info": file_info.dict()
    }
    
    return {
        "message": "File uploaded with metadata",
        "metadata": metadata
    }

@app.get("/files", response_model=List[FileInfo])
async def list_uploaded_files():
    """List all uploaded files"""
    files = []
    
    # Scan upload directories
    for category in ["images", "documents"]:
        category_path = os.path.join(UPLOAD_DIR, category)
        if os.path.exists(category_path):
            for filename in os.listdir(category_path):
                if not filename.startswith("thumb_"):  # Skip thumbnails
                    file_path = os.path.join(category_path, filename)
                    if os.path.isfile(file_path):
                        file_size = os.path.getsize(file_path)
                        file_info = FileInfo(
                            filename=filename,
                            size=file_size,
                            content_type="application/octet-stream",  # You could detect this
                            upload_time=datetime.fromtimestamp(os.path.getctime(file_path)),
                            file_path=f"/uploads/{category}/{filename}",
                            thumbnail_path=f"/uploads/{category}/thumb_{filename}" if os.path.exists(os.path.join(category_path, f"thumb_{filename}")) else None
                        )
                        files.append(file_info)
    
    return files

@app.get("/files/{category}")
async def list_files_by_category(category: str):
    """List files by category"""
    category_path = os.path.join(UPLOAD_DIR, category)
    if not os.path.exists(category_path):
        raise HTTPException(status_code=404, detail="Category not found")
    
    files = []
    for filename in os.listdir(category_path):
        if not filename.startswith("thumb_"):
            file_path = os.path.join(category_path, filename)
            if os.path.isfile(file_path):
                file_size = os.path.getsize(file_path)
                file_info = FileInfo(
                    filename=filename,
                    size=file_size,
                    content_type="application/octet-stream",
                    upload_time=datetime.fromtimestamp(os.path.getctime(file_path)),
                    file_path=f"/uploads/{category}/{filename}",
                    thumbnail_path=f"/uploads/{category}/thumb_{filename}" if os.path.exists(os.path.join(category_path, f"thumb_{filename}")) else None
                )
                files.append(file_info)
    
    return {"category": category, "files": files}

@app.delete("/files/{filename}")
async def delete_file(filename: str):
    """Delete a specific file"""
    # Find file in upload directories
    for category in ["images", "documents"]:
        file_path = os.path.join(UPLOAD_DIR, category, filename)
        if os.path.exists(file_path):
            # Delete main file
            os.remove(file_path)
            
            # Delete thumbnail if exists
            thumbnail_path = os.path.join(UPLOAD_DIR, category, f"thumb_{filename}")
            if os.path.exists(thumbnail_path):
                os.remove(thumbnail_path)
            
            return {"message": f"File {filename} deleted successfully"}
    
    raise HTTPException(status_code=404, detail="File not found")

@app.get("/stats")
async def get_upload_stats():
    """Get upload statistics"""
    total_files = 0
    total_size = 0
    category_stats = {}
    
    for category in ["images", "documents"]:
        category_path = os.path.join(UPLOAD_DIR, category)
        if os.path.exists(category_path):
            category_files = 0
            category_size = 0
            
            for filename in os.listdir(category_path):
                if not filename.startswith("thumb_"):
                    file_path = os.path.join(category_path, filename)
                    if os.path.isfile(file_path):
                        category_files += 1
                        category_size += os.path.getsize(file_path)
            
            category_stats[category] = {
                "files": category_files,
                "size_mb": round(category_size / (1024 * 1024), 2)
            }
            
            total_files += category_files
            total_size += category_size
    
    return {
        "total_files": total_files,
        "total_size_mb": round(total_size / (1024 * 1024), 2),
        "categories": category_stats
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
