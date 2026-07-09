import chromadb
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")

client = chromadb.PersistentClient(path="./chroma_db")

collection = client.get_or_create_collection("docs")

docs = [
    "Our company sells AI chatbot software.",
    "You can integrate the chatbot using a script tag.",
    "Support email is support@example.com"
]

embeddings = model.encode(docs)

for i, doc in enumerate(docs):
    collection.add(
        documents=[doc],
        embeddings=[embeddings[i].tolist()],
        ids=[str(i)]
    )

print("Documents added to Chroma DB")