import sys
sys.path.append('.')
from app.services.rag_service import RAGService

# Initialize the index
RAGService.initialize_index()

# Test query
query = "چه محصولاتی دارید؟"
results = RAGService._collection.query(
    query_texts=[query],
    n_results=5,
    include=['distances', 'documents', 'metadatas']
)

print("Query:", query)
print("Results:")
print("Documents:", results.get('documents', []))
print("Distances:", results.get('distances', []))
print("Metadatas:", results.get('metadatas', []))




