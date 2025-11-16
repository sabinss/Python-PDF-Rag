from langchain_openai import OpenAIEmbeddings
import os
from dotenv import load_dotenv

load_dotenv()

# OpenAI embedding model configuration
# text-embedding-3-small: 1536 dimensions (recommended for most use cases)
# text-embedding-3-large: 3072 dimensions (default), can be reduced to 2048, 1024, 512, 256
# Using text-embedding-3-large with 2048 dimensions for better accuracy while matching Pinecone index
EMBEDDING_MODEL = "text-embedding-3-large"
EMBEDDING_DIMENSION = 2048  # Must match Pinecone index dimension

embeddings = OpenAIEmbeddings(
    model=EMBEDDING_MODEL,
    api_key=os.getenv("OPENAI_API_KEY"),
    dimensions=EMBEDDING_DIMENSION,  # Explicitly set dimension
)