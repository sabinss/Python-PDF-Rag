"""
Celery tasks for PDF embedding processing.
These tasks run in the background using Celery workers.
"""
import os
import sys
import uuid
import logging
from datetime import datetime
from pathlib import Path

# Add parent directory to path to import modules
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from celery_setup.celery_app import celery_app
from vector_stores.pinecone import vector_store

# Configure logger for Celery task
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


@celery_app.task(bind=True, name="process_pdf_embeddings")
def process_pdf_embeddings(self, file_path: str, file_name: str):
    """
    Background task to process PDF file, extract text, chunk it, and store embeddings.
    
    Args:
        file_path: Path to the uploaded PDF file
        file_name: Original filename
        
    Returns:
        dict: Processing results with file_id, num_chunks, and status
    """
    # Debug prints - these will appear in the CELERY WORKER console, not FastAPI server console
    print("\n" + "=" * 80)
    print("🔄 CELERY TASK STARTED - process_pdf_embeddings")
    print("=" * 80)
    print(f"📋 Task ID: {self.request.id}")
    print(f"📄 File Name: {file_name}")
    print(f"📁 File Path: {file_path}")
    print(f"🔗 Task Name: {self.name}")
    print("=" * 80)
    
    # Also use logger (will show in worker logs)
    logger.info(f"Task {self.request.id} started: Processing PDF file {file_name}")
    logger.info(f"File path: {file_path}")
    
    try:
        # Update task state to STARTED
        self.update_state(
            state='PROCESSING',
            meta={'status': 'Loading PDF file...', 'progress': 10}
        )
        
        print("✅ Task state updated to PROCESSING")
        logger.info("Loading PDF file...")
        
        # ✅ Load PDF and extract text
        print(f"📖 Loading PDF from: {file_path}")
        logger.info(f"Loading PDF from: {file_path}")
        
        loader = PyPDFLoader(file_path=file_path)
        docs = loader.load()
        
        print(f"✅ Loaded {len(docs)} pages from PDF")
        logger.info(f"Loaded {len(docs)} pages from PDF")
        
        if not docs:
            error_msg = "PDF file is empty or could not be read."
            print(f"❌ Error: {error_msg}")
            logger.error(error_msg)
            raise ValueError(error_msg)
        
        # Update task state
        self.update_state(
            state='PROCESSING',
            meta={'status': 'Splitting documents into chunks...', 'progress': 30}
        )
        
        # ✅ Split documents into chunks
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=100,
        )
        split_docs = text_splitter.split_documents(docs)
        
        # Update task state
        self.update_state(
            state='PROCESSING',
            meta={'status': 'Adding metadata to chunks...', 'progress': 50}
        )
        
        # ✅ Add metadata to each document chunk
        file_id = str(uuid.uuid4())
        for doc in split_docs:
            # Preserve existing metadata
            if not doc.metadata:
                doc.metadata = {}
            
            # Add file-specific metadata
            doc.metadata.update({
                "file_name": file_name,
                "pdf_id": file_id,
                "chunk_index": i,
                "text": doc.page_content,
            })
            
            # Preserve page number if available
            if "page" in doc.metadata:
                doc.metadata["page_number"] = doc.metadata["page"]
        
        # Update task state
        self.update_state(
            state='PROCESSING',
            meta={'status': 'Generating embeddings and storing in vector database...', 'progress': 70}
        )

        
        # ✅ Add documents to vector store (synchronous method for Celery)
        added_ids = vector_store.add_documents(
            documents=split_docs,
        )
        
        # Update task state to SUCCESS
        print(f"✅ Successfully processed {len(split_docs)} chunks")
        print(f"📊 File ID: {file_id}")
        logger.info(f"Successfully processed {len(split_docs)} chunks for file {file_name}")
        
        self.update_state(
            state='SUCCESS',
            meta={
                'status': 'PDF processed and stored successfully',
                'file_name': file_name,
                'file_id': file_id,
                'num_chunks': len(split_docs),
                'chunk_ids': added_ids[:5],  # Return first 5 IDs as sample
                'progress': 100
            }
        )
        
        print("=" * 80)
        print("🎉 TASK COMPLETED SUCCESSFULLY")
        print("=" * 80 + "\n")
        logger.info(f"Task {self.request.id} completed successfully")
        
        return {
            "status": "success",
            "message": "PDF processed and stored successfully",
            "file_name": file_name,
            "file_id": file_id,
            "num_chunks": len(split_docs),
            "chunk_ids": added_ids[:5],
        }
        
    except Exception as e:
        # Update task state to FAILURE
        error_message = str(e)
        
        print("\n" + "=" * 80)
        print("❌ TASK FAILED")
        print("=" * 80)
        print(f"Error: {error_message}")
        print(f"Error type: {type(e).__name__}")
        print("=" * 80 + "\n")
        
        logger.error(f"Task {self.request.id} failed: {error_message}", exc_info=True)
        
        self.update_state(
            state='FAILURE',
            meta={
                'status': 'Error processing PDF',
                'error': error_message,
                'progress': 0
            }
        )
        raise Exception(f"Error processing PDF: {error_message}")
