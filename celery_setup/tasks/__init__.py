from . import embeddings

# Explicitly import the task function to ensure it's registered
from .embeddings import process_pdf_embeddings

__all__ = ['embeddings', 'process_pdf_embeddings']
