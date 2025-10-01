
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
from db import init_db, store_document, get_all_documents_and_embeddings

app = FastAPI()

# Allow CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()

class ChatRequest(BaseModel):
    message: str

class ChatResponse(BaseModel):
    response: str

class DocumentRequest(BaseModel):
    content: str
    metadata: dict
    embedding: list

@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    # TODO: Integrate with your RAG logic
    # For now, echo the message
    return ChatResponse(response=f"Echo: {request.message}")

@app.post("/document")
async def add_document(doc: DocumentRequest):
    store_document(doc.content, doc.metadata, doc.embedding)
    return {"status": "success"}

@app.get("/documents")
async def get_documents():
    docs = get_all_documents_and_embeddings()
    # Convert numpy arrays to lists for JSON serialization
    for d in docs:
        d["embedding"] = d["embedding"].tolist()
    return {"documents": docs}
