import os
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_community.document_loaders.markdown import UnstructuredMarkdownLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import Chroma
from pathlib import Path

load_dotenv()
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1000"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "200"))

DOCS_DIR = Path(os.getenv("DOCS_DIR", "./docs"))
PERSIST_DIR = os.getenv("PERSIST_DIR", "./storage")
EMBED_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")

def load_docs():
    docs = []
    for p in DOCS_DIR.rglob("*"):
        if p.suffix.lower() in [".pdf", ".txt", ".md", ".markdown"]:
            if p.suffix.lower() == ".pdf":
                loader = PyPDFLoader(str(p))
            elif p.suffix.lower() == ".txt":
                loader = TextLoader(str(p), encoding="utf-8")
            else:
                loader = UnstructuredMarkdownLoader(str(p))
            docs.extend(loader.load())
    return docs

def main():
    DOCS_DIR.mkdir(exist_ok=True, parents=True)
    docs = load_docs()
    if not docs:
        print("No documents found in ./docs. Add PDFs/TXT/MD and re-run.")
        return

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
    )
    chunks = splitter.split_documents(docs)
    for i, c in enumerate(chunks):
        # keep filename as a 'source'
        if "source" not in c.metadata:
            c.metadata["source"] = c.metadata.get("file_path", f"chunk_{i}")

    embeddings = OpenAIEmbeddings(model=EMBED_MODEL)
    Chroma.from_documents(
        chunks,
        embedding=embeddings,
        persist_directory=PERSIST_DIR,
        collection_name="docs",
    )
    print(f"Ingested {len(chunks)} chunks → {PERSIST_DIR}")

if __name__ == "__main__":
    main()
