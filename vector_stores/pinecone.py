import os
from dotenv import load_dotenv
from pinecone import Pinecone, ServerlessSpec

# Load environment variables first
load_dotenv()

# Import after load_dotenv to ensure env vars are loaded
from embeddings.openai import embeddings, EMBEDDING_DIMENSION
from langchain_pinecone import PineconeVectorStore

# Initialize Pinecone client
pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))

# Get index name from environment
index_name = os.getenv("PINECONE_INDEX_NAME")

if not index_name:
    raise ValueError("PINECONE_INDEX_NAME environment variable is not set")

# Verify Pinecone connection and check/create index with correct dimensions
try:
    # List all indexes
    existing_indexes = pc.list_indexes()
    print("✅ Pinecone connection successful!")
    print("Available indexes:", [idx["name"] for idx in existing_indexes])
    
    # Check if index exists
    index_exists = any(idx["name"] == index_name for idx in existing_indexes)
    
    if not index_exists:
        print(f"⚠️  Index '{index_name}' does not exist. Creating it with dimension {EMBEDDING_DIMENSION}...")
        
        # Create index with matching dimension
        pc.create_index(
            name=index_name,
            dimension=EMBEDDING_DIMENSION,  # Must match OpenAI embedding dimension
            metric="cosine",  # Cosine similarity is standard for embeddings
            spec=ServerlessSpec(
                cloud="aws",  # Change to 'gcp' or 'azure' if needed
                region="us-east-1"  # Change to your preferred region
            )
        )
        print(f"✅ Index '{index_name}' created successfully with dimension {EMBEDDING_DIMENSION}")
    else:
        # Verify existing index has correct dimension
        index_info = pc.describe_index(index_name)
        existing_dimension = index_info.dimension
        
        if existing_dimension != EMBEDDING_DIMENSION:
            raise ValueError(
                f"❌ Dimension mismatch! "
                f"Pinecone index '{index_name}' has dimension {existing_dimension}, "
                f"but OpenAI embeddings use dimension {EMBEDDING_DIMENSION}. "
                f"Please recreate the index with dimension {EMBEDDING_DIMENSION}."
            )
        else:
            print(f"✅ Index '{index_name}' exists with correct dimension {EMBEDDING_DIMENSION}")
            
except Exception as e:
    print(f"❌ Pinecone connection/index check failed: {e}")
    raise

# Initialize Pinecone vector store
# PineconeVectorStore reads PINECONE_API_KEY from environment automatically
vector_store = PineconeVectorStore(
    index_name=index_name,
    embedding=embeddings,
)