import os
from typing import List, Optional, Dict, Any
from dotenv import load_dotenv
from fastapi import FastAPI, Body
from pydantic import BaseModel
from langchain_community.vectorstores import Chroma
from langchain_openai import OpenAIEmbeddings, ChatOpenAI

load_dotenv()

PERSIST_DIR = os.getenv("PERSIST_DIR", "./storage")
EMBED_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
CHAT_MODEL = os.getenv("CHAT_MODEL", "gpt-4o-mini")
TOP_K = int(os.getenv("TOP_K", "4"))

with open("rag_prompt.txt", "r", encoding="utf-8") as f:
    RAG_TEMPLATE = f.read()

# Init vector store and models
embeddings = OpenAIEmbeddings(model=EMBED_MODEL)
vdb = Chroma(
    persist_directory=PERSIST_DIR,
    embedding_function=embeddings,
    collection_name="docs",
)
llm = ChatOpenAI(model=CHAT_MODEL, temperature=0)

app = FastAPI(title="RAG Chat API")

class IngestResponse(BaseModel):
    ok: bool
    message: str

class ChatRequest(BaseModel):
    question: str
    top_k: Optional[int] = None

class ChatSource(BaseModel):
    source: str
    score: float
    preview: Optional[str] = None

class ChatResponse(BaseModel):
    answer: str
    sources: List[ChatSource]

@app.get("/health")
def health():
    return {"ok": True}

@app.post("/reindex", response_model=IngestResponse)
def reindex():
    # simple trigger to tell the operator to run ingest.py
    return {"ok": True, "message": "Run `python ingest.py` after placing docs in ./docs"}

@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    k = req.top_k or TOP_K
    # Retrieve
    results = vdb.similarity_search_with_score(req.question, k=k)

    # Build context block with short previews
    ctx_parts = []
    sources: List[ChatSource] = []
    for doc, score in results:
        src = doc.metadata.get("source", "unknown")
        preview = (doc.page_content[:300] + "…") if len(doc.page_content) > 300 else doc.page_content
        ctx_parts.append(f"[{src}]\n{doc.page_content}")
        sources.append(ChatSource(source=src, score=float(score), preview=preview))
    context = "\n\n---\n\n".join(ctx_parts) if ctx_parts else "NO_CONTEXT"

    # Compose prompt
    prompt = RAG_TEMPLATE.format(question=req.question, context=context)

    # Generate
    msg = [{"role": "system", "content": prompt}]
    out = llm.invoke(msg)

    return ChatResponse(answer=out.content, sources=sources)
