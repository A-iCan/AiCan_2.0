import os
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.document_loaders import DirectoryLoader, TextLoader
from langchain.vectorstores import Chroma
from langchain.embeddings import SentenceTransformerEmbeddings

# --- CONFIGURATION ---
CONTEXT_DIR = "./context/local_rag_storage" # Where your codebase is indexed
CHROMA_DB_PATH = "./.chroma_db_local"
EMBEDDING_MODEL = "all-MiniLM-L6-v2" # Small, fast, local

class LocalRAGService:
    
    def __init__(self):
        self.embedding_function = SentenceTransformerEmbeddings(
            model_name=EMBEDDING_MODEL
        )
        if not os.path.exists(CHROMA_DB_PATH):
            print("Local RAG: No index found. Indexing codebase...")
            self._index_codebase()
        
        self.db = Chroma(
            persist_directory=CHROMA_DB_PATH,
            embedding_function=self.embedding_function
        )
        print("Local RAG Service: Ready.")

    def _index_codebase(self):
        """One-time indexing of the codebase."""
        print(f"Loading documents from {CONTEXT_DIR}...")
        loader = DirectoryLoader(CONTEXT_DIR, glob="**/*.py", loader_cls=TextLoader)
        documents = loader.load()
        
        print("Splitting documents...")
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200
        )
        chunks = text_splitter.split_documents(documents)
        
        print("Creating local vector store...")
        db = Chroma.from_documents(
            chunks,
            self.embedding_function,
            persist_directory=CHROMA_DB_PATH
        )
        db.persist()
        print("Indexing complete.")

    def get_context_for_prompt(self, query: str, k: int = 5) -> str:
        """
        Retrieves the most relevant context snippets for a query.
        This is the "Neural Network Pruning" for the prompt.
        """
        print(f"Local RAG: Retrieving context for query: {query}")
        results = self.db.similarity_search(query, k=k)
        
        context_str = "\n---\n".join([doc.page_content for doc in results])
        return context_str

# --- Main execution (for testing or running as a separate service) ---
if __name__ == "__main__":
    # 1. Create a dummy file to index
    os.makedirs(CONTEXT_DIR, exist_ok=True)
    with open(f"{CONTEXT_DIR}/dummy_module.py", "w") as f:
        f.write("def hello_world(): \n    print('This is the function to find')")
    
    # 2. Initialize the service (this will trigger indexing)
    rag_service = LocalRAGService()
    
    # 3. Query it
    context = rag_service.get_context_for_prompt("How do I say hello?")
    print("\n--- RETRIEVED CONTEXT ---")
    print(context)

