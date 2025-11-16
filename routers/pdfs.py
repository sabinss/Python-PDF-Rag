from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
import os
import uuid
from datetime import datetime
from vector_stores.pinecone import vector_store

router = APIRouter()


UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/create-embeddings")
async def create_embeddings(file: UploadFile = File(...)):
    """
    Upload a PDF file, extract text, split into chunks, and store in Pinecone vector store.
    
    Args:
        file: PDF file to upload
        
    Returns:
        JSON response with processing results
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

        # ✅ Load PDF and extract text
        loader = PyPDFLoader(file_path=file_path)
        docs = loader.load()
        
        if not docs:
            raise HTTPException(status_code=400, detail="PDF file is empty or could not be read.")
        
        # ✅ Split documents into chunks
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=100,
        )
        split_docs = text_splitter.split_documents(docs)
        
        # ✅ Add metadata to each document chunk
        file_id = str(uuid.uuid4())
        for i, doc in enumerate(split_docs):
            # Preserve existing metadata
            if not doc.metadata:
                doc.metadata = {}
            
            # Add file-specific metadata
            doc.metadata.update({
                "file_name": file_name,
                "file_id": file_id,
                "chunk_index": i,
                "total_chunks": len(split_docs),
                "source": file_path,
            })
            
            # Preserve page number if available
            if "page" in doc.metadata:
                doc.metadata["page_number"] = doc.metadata["page"]
        
        # ✅ Add documents to vector store (using async method)
        # Generate unique IDs for each chunk
        chunk_ids = [f"{file_id}_chunk_{i}" for i in range(len(split_docs))]
        
        try:
            # Use async method since we're in an async FastAPI route
            added_ids = await vector_store.aadd_documents(
                documents=split_docs,
                ids=chunk_ids,
            )
            
            return {
                "message": "PDF processed and stored successfully",
                "file_name": file_name,
                "file_id": file_id,
                "num_chunks": len(split_docs),
                "chunk_ids": added_ids[:5],  # Return first 5 IDs as sample
                "sample_chunks": [
                    {
                        "content": doc.page_content[:200] + "..." if len(doc.page_content) > 200 else doc.page_content,
                        "metadata": doc.metadata
                    } 
                    for doc in split_docs[:2]
                ],
            }
        except Exception as e:
            raise HTTPException(
                status_code=500, 
                detail=f"Error storing documents in vector store: {str(e)}"
            )
            
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        # Handle any other unexpected errors
        raise HTTPException(
            status_code=500,
            detail=f"Error processing PDF: {str(e)}"
        )