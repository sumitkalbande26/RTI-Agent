import os
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_qdrant import QdrantVectorStore
from langchain_openai import OpenAIEmbeddings
from qdrant_client import QdrantClient

load_dotenv()

# --- Global instances — ek baar load hote hain ---
embedding_model = OpenAIEmbeddings(model="text-embedding-3-small")

qdrant_client = QdrantClient(
    url=os.getenv("QDRANT_URL", "http://localhost:6333"),
    api_key=os.getenv("QDRANT_API_KEY", None),
)

COLLECTION_NAME = "rti_collection"


# -----------------------------------------------
# INDEXING — Sirf ek baar run karo
# -----------------------------------------------
def load_and_index_pdf(pdf_path: str, collection_name: str = COLLECTION_NAME):
    """PDF load karo, chunk karo, OpenAI se embed karo, Qdrant mein store karo."""

    print(f"Loading PDF: {pdf_path}")
    loader = PyPDFLoader(file_path=pdf_path)
    docs   = loader.load()
    print(f"Pages loaded: {len(docs)}")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=150
    )
    chunks = splitter.split_documents(docs)

    # Metadata add karo har chunk mein
    for chunk in chunks:
        chunk.metadata["source"]     = pdf_path
        chunk.metadata["collection"] = collection_name

    print(f"Chunks created: {len(chunks)} — embedding with OpenAI...")

    vector_store = QdrantVectorStore.from_documents(
        documents=chunks,
        embedding=embedding_model,
        url=os.getenv("QDRANT_URL", "http://localhost:6333"),
        api_key=os.getenv("QDRANT_API_KEY", None),
        collection_name=collection_name,
        force_recreate=False  # False — collection already banai hai humne
    )

    print(f"Indexed {len(chunks)} chunks into '{collection_name}'")
    return len(chunks)


# -----------------------------------------------
# SEARCH — research_node use karta hai
# -----------------------------------------------
def search_query(query: str, collection_name: str = COLLECTION_NAME, k: int = 3):
    """Semantic search — query ke similar chunks dhundho."""

    vector_store = QdrantVectorStore(
        client=qdrant_client,
        collection_name=collection_name,
        embedding=embedding_model,
    )

    results = vector_store.similarity_search(query, k=k)
    return results


# -----------------------------------------------
# ASYNC SEARCH — FastAPI ke liye
# -----------------------------------------------
async def async_search_query(query: str, collection_name: str = COLLECTION_NAME, k: int = 3):
    """Async version — FastAPI endpoints mein use karo."""
    import asyncio
    loop    = asyncio.get_event_loop()
    results = await loop.run_in_executor(
        None,
        lambda: search_query(query, collection_name, k)
    )
    return results


# -----------------------------------------------
# RUN DIRECTLY — python rag/qdrant_store.py
# -----------------------------------------------
if __name__ == "__main__":
    PDF_PATH = "data/raw/RTI_ACT_2005.pdf"

    # Check karo PDF exist karti hai
    if not os.path.exists(PDF_PATH):
        # sample.pdf bhi try karo
        if os.path.exists("sample.pdf"):
            PDF_PATH = "sample.pdf"
            print(f"Using: sample.pdf")
        else:
            print(f"PDF not found: {PDF_PATH}")
            print("Please place RTI_ACT_2005.pdf in data/raw/ folder")
            exit(1)

    total = load_and_index_pdf(PDF_PATH)
    print(f"\nDone! {total} chunks indexed.")
    print("Testing search...")

    results = search_query("RTI application Section 6 how to file")
    print(f"Search test: {len(results)} results found")
    if results:
        print(f"Sample: {results[0].page_content[:150]}")