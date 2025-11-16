from fastapi import APIRouter, HTTPException, UploadFile, File
import os
import sys
from pathlib import Path
from datetime import datetime

# Add server directory to path to ensure local imports work
server_dir = Path(__file__).parent.parent
if str(server_dir) not in sys.path:
    sys.path.insert(0, str(server_dir))

from celery.result import AsyncResult
from celery_setup.celery_app import celery_app
from celery_setup.tasks.embeddings import process_pdf_embeddings

router = APIRouter()

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/create-embeddings")
async def create_embeddings(file: UploadFile = File(...)):
    """
    Upload a PDF file and trigger background processing with Celery.
    The file will be processed asynchronously: extract text, split into chunks, and store in Pinecone vector store.
    
    Args:
        file: PDF file to upload
        
    Returns:
        JSON response with task_id for tracking processing status
    """
    try:
        # ✅ Check if file is PDF
        if file.content_type != "application/pdf":
            raise HTTPException(status_code=400, detail="Only PDF files are allowed.")
        
        # ✅ Save file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_name = f"{timestamp}_{file.filename}"
        file_path = os.path.join(UPLOAD_DIR, file_name)

        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        try:
            # Try using the task function directly
            print("\n📤 Sending task using .delay()...")
            task = process_pdf_embeddings.delay(file_path, file_name)
            print(f"✅ Task sent successfully!")
            print(f"📋 Task ID: {task.id}")
            print(f"📊 Task State: {task.state}")
            print("=" * 60 + "\n")
        except Exception as task_error:
            print(f"\n❌ Failed to send task using .delay(): {str(task_error)}")
            print(f"   Error type: {type(task_error).__name__}")
            
            # Try alternative method using send_task
            print("\n🔄 Trying alternative method: send_task()...")
            try:
                task = celery_app.send_task(
                    "process_pdf_embeddings",
                    args=[file_path, file_name]
                )
                print(f"✅ Task sent successfully using send_task()!")
                print(f"📋 Task ID: {task.id}")
                print(f"📊 Task State: {task.state}")
                print("=" * 60 + "\n")
            except Exception as send_error:
                print(f"❌ Failed to send task using send_task(): {str(send_error)}")
                print(f"   Error type: {type(send_error).__name__}")
                import traceback
                traceback.print_exc()
                print("=" * 60 + "\n")
                raise HTTPException(
                    status_code=500,
                    detail=f"Failed to trigger background task: {str(send_error)}. Make sure Celery worker is running and Redis is connected."
                )
        
        return {
            "message": "PDF upload successful. Processing started in background.",
            "task_id": task.id,
            "file_name": file_name,
            "status": "PENDING",
            "status_url": f"/api/pdfs/task-status/{task.id}"
        }
            
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        # Handle any other unexpected errors
        raise HTTPException(
            status_code=500,
            detail=f"Error uploading PDF: {str(e)}"
        )


@router.get("/task-status/{task_id}")
async def get_task_status(task_id: str):
    """
    Get the status of a background processing task.
    
    Args:
        task_id: The task ID returned from /create-embeddings endpoint
        
    Returns:
        JSON response with task status and results (if completed)
    """
    try:
        task_result = AsyncResult(task_id, app=celery_app)
        
        if task_result.state == 'PENDING':
            response = {
                "task_id": task_id,
                "state": task_result.state,
                "status": "Task is waiting to be processed",
                "progress": 0
            }
        elif task_result.state == 'PROCESSING':
            response = {
                "task_id": task_id,
                "state": task_result.state,
                "status": task_result.info.get('status', 'Processing...'),
                "progress": task_result.info.get('progress', 0)
            }
        elif task_result.state == 'SUCCESS':
            response = {
                "task_id": task_id,
                "state": task_result.state,
                "status": "Task completed successfully",
                "result": task_result.info,
                "progress": 100
            }
        elif task_result.state == 'FAILURE':
            response = {
                "task_id": task_id,
                "state": task_result.state,
                "status": "Task failed",
                "error": task_result.info.get('error', str(task_result.info)),
                "progress": 0
            }
        else:
            response = {
                "task_id": task_id,
                "state": task_result.state,
                "status": f"Task state: {task_result.state}",
                "info": task_result.info
            }
        
        return response
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error checking task status: {str(e)}"
        )