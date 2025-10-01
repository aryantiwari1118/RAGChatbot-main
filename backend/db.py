import sqlite3
import numpy as np
import json

DB_PATH = "data/ragchatbot.db"

# Create tables for documents and embeddings
CREATE_DOCS_TABLE = """
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    content TEXT NOT NULL,
    metadata TEXT
);
"""
CREATE_EMBEDDINGS_TABLE = """
CREATE TABLE IF NOT EXISTS embeddings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER,
    embedding BLOB,
    FOREIGN KEY(document_id) REFERENCES documents(id)
);
"""

def get_db():
    conn = sqlite3.connect(DB_PATH)
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute(CREATE_DOCS_TABLE)
    c.execute(CREATE_EMBEDDINGS_TABLE)
    conn.commit()
    conn.close()

# Store a document and its embedding
def store_document(content, metadata, embedding):
    conn = get_db()
    c = conn.cursor()
    c.execute("INSERT INTO documents (content, metadata) VALUES (?, ?)", (content, json.dumps(metadata)))
    doc_id = c.lastrowid
    emb_blob = np.array(embedding, dtype=np.float32).tobytes()
    c.execute("INSERT INTO embeddings (document_id, embedding) VALUES (?, ?)", (doc_id, emb_blob))
    conn.commit()
    conn.close()

# Retrieve all documents and embeddings
def get_all_documents_and_embeddings():
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT documents.id, documents.content, documents.metadata, embeddings.embedding FROM documents JOIN embeddings ON documents.id = embeddings.document_id")
    results = []
    for doc_id, content, metadata, emb_blob in c.fetchall():
        embedding = np.frombuffer(emb_blob, dtype=np.float32)
        results.append({"id": doc_id, "content": content, "metadata": json.loads(metadata), "embedding": embedding})
    conn.close()
    return results

# Example usage
if __name__ == "__main__":
    init_db()
    # store_document("Example text", {"source": "manual"}, [0.1, 0.2, 0.3])
    # docs = get_all_documents_and_embeddings()
    # print(docs)
