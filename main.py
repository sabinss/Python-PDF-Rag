from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI(title="PDF Chat API", version="1.0.0")

from routers import pdfs


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],        # ✅ Which origins (domains) can make requests
    allow_credentials=True,     # ✅ Whether to allow cookies, tokens, etc.
    allow_methods=["*"],        # ✅ Which HTTP methods are allowed (GET, POST, PUT, etc.)
    allow_headers=["*"],        # ✅ Which headers are allowed (e.g. Authorization, Content-Type)
)

# Include routers
app.include_router(pdfs.router, prefix="/api/pdfs", tags=["pdfs"])

@app.get("/")
def health_check():
    return {"message": "Hello World"}

