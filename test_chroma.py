import chromadb
from chromadb.utils import embedding_functions
import os

# تنظیمات ChromaDB
CHROMA_PATH = os.path.join(os.getcwd(), "chroma_db")
COLLECTION_NAME = "farsi_docs"

# اتصال به ChromaDB
client = chromadb.PersistentClient(path=CHROMA_PATH)
embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)

collection = client.get_or_create_collection(
    name=COLLECTION_NAME,
    embedding_function=embedding_fn,
)

# تست query
query = "چه محصولاتی دارید؟"

# Test knowledge base query with threshold
kb_results = collection.query(
    query_texts=[query],
    n_results=10,  # Get more results to see filtering effect
    where={"type": "knowledge_base"},
    include=['distances', 'documents', 'metadatas']
)

print("\n--- Knowledge Base Results (with threshold simulation) ---")
print("Number of KB results:", len(kb_results.get('documents', [[]])[0]) if kb_results.get('documents') else 0)

threshold = 0.75  # Same as our new code
filtered_count = 0

if kb_results.get('documents') and kb_results['documents'][0]:
    for i, doc in enumerate(kb_results['documents'][0]):
        distance = kb_results.get('distances', [[]])[0][i] if kb_results.get('distances') else None
        metadata = kb_results.get('metadatas', [[]])[0][i] if kb_results.get('metadatas') else None

        if distance and distance <= threshold:
            filtered_count += 1
            print(f"\n--- KB Result {filtered_count} (PASS threshold {threshold}) ---")
            print(f"Distance: {distance}")
            print(f"Metadata: {metadata}")
            print(f"Content length: {len(doc)} chars")
        else:
            print(f"\n--- KB Result {i+1} (FILTERED - distance {distance} > {threshold}) ---")

print(f"\nFiltered results: {filtered_count} out of {len(kb_results.get('documents', [[]])[0])}")
results = collection.query(
    query_texts=[query],
    n_results=5,
    include=['distances', 'documents', 'metadatas']
)

print("Query: che mahsulati darid?")
print("\nResults:")
print("Number of results:", len(results.get('documents', [[]])[0]) if results.get('documents') else 0)

if results.get('documents') and results['documents'][0]:
    for i, doc in enumerate(results['documents'][0]):
        distance = results.get('distances', [[]])[0][i] if results.get('distances') else None
        metadata = results.get('metadatas', [[]])[0][i] if results.get('metadatas') else None
        print(f"\n--- Result {i+1} ---")
        print(f"Distance: {distance}")
        print(f"Metadata: {metadata}")
        print(f"Content length: {len(doc)} chars")
