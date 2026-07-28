"""Script untuk meng-ingest dokumen SOP tambang ke dalam Vector Database FAISS.
Dilakukan agar BI Agent bisa melakukan RAG secara 100% Offline.
Menggunakan model embedding ringan: 'all-MiniLM-L6-v2' via HuggingFace/SentenceTransformers.
"""
import os
import pathlib

from langchain_community.document_loaders import TextLoader
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter

BASE_DIR = pathlib.Path(__file__).parent.parent.parent.parent
DOCS_DIR = BASE_DIR / "data" / "docs"
DB_DIR = BASE_DIR / "data" / "faiss_index"

def ingest_all():
    print(f"Mengambil dokumen dari {DOCS_DIR}")
    
    documents = []
    for filename in os.listdir(DOCS_DIR):
        if filename.endswith(".txt"):
            loader = TextLoader(os.path.join(DOCS_DIR, filename))
            documents.extend(loader.load())

    if not documents:
        print("Tidak ada dokumen .txt yang ditemukan!")
        return

    # Memecah dokumen menjadi potongan-potongan teks kecil agar mudah dicari VectorDB
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    texts = text_splitter.split_documents(documents)
    
    print(f"Total dokumen: {len(documents)}, dipecah menjadi {len(texts)} chunks.")

    # Menggunakan model embedding offline dari HuggingFace 
    # (akan diunduh ke cache lokal pada kali pertama, selanjutnya offline)
    print("Menginisiasi model embedding 'all-MiniLM-L6-v2'...")
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

    print("Membangun FAISS Vector Database...")
    vectorstore = FAISS.from_documents(texts, embeddings)
    
    os.makedirs(DB_DIR, exist_ok=True)
    vectorstore.save_local(str(DB_DIR))
    
    print(f"Berhasil! Vector Database FAISS disimpan di {DB_DIR}")

if __name__ == "__main__":
    ingest_all()
