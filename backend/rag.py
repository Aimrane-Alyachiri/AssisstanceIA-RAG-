from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from langchain.prompts import ChatPromptTemplate
from langchain_community.document_loaders import PyPDFLoader
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

import os


BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
load_dotenv(BASE_DIR / ".env")

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
FAISS_DIR = BASE_DIR / "faiss_index"


def _pdf_dir() -> Path:
    configured_dir = os.getenv("PDF_DIR")
    if configured_dir:
        return Path(configured_dir).expanduser().resolve()

    backend_pdf_dir = BASE_DIR / "PDF"
    if backend_pdf_dir.exists():
        return backend_pdf_dir

    return PROJECT_DIR / "PDF"


def _load_pdf_documents(pdf_dir: Path) -> list[Document]:
    pdf_files = sorted(pdf_dir.glob("*.pdf"))
    if not pdf_files:
        raise ValueError(f"No PDF files found in {pdf_dir}")

    documents: list[Document] = []
    for pdf_file in pdf_files:
        loader = PyPDFLoader(str(pdf_file))
        loaded_pages = loader.load()
        for page in loaded_pages:
            page.metadata["source"] = pdf_file.name
        documents.extend(loaded_pages)

    return documents


def _split_documents(documents: list[Document]) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=180,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    return splitter.split_documents(documents)


@lru_cache(maxsize=1)
def get_embeddings() -> HuggingFaceEmbeddings:
    return HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)

@lru_cache(maxsize=1)
def get_vector_store() -> FAISS:
    pdf_dir = _pdf_dir()
    if not pdf_dir.exists():
        raise ValueError(f"PDF directory does not exist: {pdf_dir}")

    documents = _load_pdf_documents(pdf_dir)
    chunks = _split_documents(documents)
    if not chunks:
        raise ValueError("PDF files were loaded, but no text chunks were created.")

    return FAISS.from_documents(chunks, get_embeddings())


@lru_cache(maxsize=1)
def get_llm() -> ChatGroq:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key or api_key == "your_groq_api_key_here":
        raise ValueError("Set GROQ_API_KEY in backend/.env before starting the API.")

    return ChatGroq(
        groq_api_key=api_key,
        model=GROQ_MODEL,
        temperature=0.5,
    )


PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are AISmartSupport - Knowledge Assistant. Answer only from the provided context. "
            "If the answer is not present in the context, say that the documents do not contain enough information. "
            "Do not use outside knowledge.",
        ),
        (
            "human",
            "Context:\n{context}\n\nQuestion:\n{question}\n\nAnswer in the same language as the question.",
        ),
    ]
)


def _format_context(documents: list[Document]) -> str:
    parts = []
    for index, doc in enumerate(documents, start=1):
        source = doc.metadata.get("source", "unknown")
        page = doc.metadata.get("page")
        page_label = f", page {page + 1}" if isinstance(page, int) else ""
        parts.append(f"[{index}] Source: {source}{page_label}\n{doc.page_content}")
    return "\n\n".join(parts)


def answer_question(question: str) -> dict[str, object]:
    vector_store = get_vector_store()
    retriever = vector_store.as_retriever(search_kwargs={"k": 4})
    relevant_docs = retriever.invoke(question)

    if not relevant_docs:
        return {
            "answer": "Les documents ne contiennent pas assez d'informations pour repondre.",
            "sources": [],
        }

    context = _format_context(relevant_docs)
    messages = PROMPT.format_messages(context=context, question=question)
    response = get_llm().invoke(messages)

    sources = []
    for doc in relevant_docs:
        source = doc.metadata.get("source", "unknown")
        page = doc.metadata.get("page")
        label = f"{source} - page {page + 1}" if isinstance(page, int) else source
        if label not in sources:
            sources.append(label)

    return {"answer": response.content, "sources": sources}
