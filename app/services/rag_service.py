import os
import time
import uuid
from pathlib import Path
from typing import Optional, Tuple

import chromadb
from chromadb.utils import embedding_functions
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.core import (
    Document,
    Settings,
    StorageContext,
    VectorStoreIndex,
    SimpleDirectoryReader,
)
from llama_index.core.node_parser import SentenceSplitter
from llama_index.vector_stores.chroma import ChromaVectorStore


class RAGService:
    """
    رپر دور ChromaDB + LlamaIndex برای RAG و تاریخچه گفتگو.
    """

    DOCS_DIR = Path("./docs-content")
    CHROMA_PATH = os.path.join(os.getcwd(), "chroma_db")
    COLLECTION_NAME = "farsi_docs"
    EMBED_MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

    _client = chromadb.PersistentClient(path=CHROMA_PATH)
    _embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name=EMBED_MODEL_NAME
    )
    _collection = _client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=_embedding_fn,
    )

    _vector_store = None
    _vector_index: Optional[VectorStoreIndex] = None
    _embed_model = None

    @classmethod
    def _init_vector_store(cls):
        if cls._vector_store is None:
            cls._vector_store = ChromaVectorStore(chroma_collection=cls._collection)

    @classmethod
    def initialize_index(cls) -> bool:
        """
        ساخت یا لود ایندکس وکتوری با LlamaIndex روی Chroma.
        """
        cls._init_vector_store()
        try:
            if cls._embed_model is None:
                cls._embed_model = HuggingFaceEmbedding(
                    model_name=cls.EMBED_MODEL_NAME,
                    device="cpu",
                )
                Settings.embed_model = cls._embed_model
                Settings.chunk_size = 512

            storage_context = StorageContext.from_defaults(vector_store=cls._vector_store)

            # اگر دیتا موجود است، ایندکس را از vector store لود کن
            if cls._collection.count() > 0:
                cls._vector_index = VectorStoreIndex.from_vector_store(
                    vector_store=cls._vector_store,
                    storage_context=storage_context,
                )
                return True

            # اگر دیتایی نیست و پوشه docs وجود دارد، اسناد را ایندکس کن
            if cls.DOCS_DIR.exists():
                docs = SimpleDirectoryReader(
                    input_dir=str(cls.DOCS_DIR),
                    required_exts=[".mdx", ".txt", ".md"],
                    recursive=True,
                ).load_data()

                if docs:
                    text_splitter = SentenceSplitter(
                        chunk_size=512,
                        chunk_overlap=50,
                        separator=" ",
                    )
                    cls._vector_index = VectorStoreIndex.from_documents(
                        docs,
                        storage_context=storage_context,
                        transformations=[text_splitter],
                        show_progress=False,
                    )
                    return True

            # اگر هیچ دیتایی نیست
            cls._vector_index = VectorStoreIndex.from_vector_store(
                vector_store=cls._vector_store,
                storage_context=storage_context,
            )
            return True
        except Exception:
            return False

    @classmethod
    def add_conversation(cls, user_msg: str, bot_msg: str, national_id: str) -> None:
        """
        ذخیره گفتگو در کالکشن (برای history و جستجوی شخصی‌شده).
        """
        if not user_msg or not bot_msg:
            return

        text = f"User: {user_msg}\nBot: {bot_msg}"
        record_id = str(uuid.uuid4())

        cls._collection.add(
            documents=[text],
            metadatas=[{"national_id": national_id, "type": "conversation"}],
            ids=[record_id],
        )

    @classmethod
    def add_knowledge_base(
        cls, content: str, source: Optional[str], tags: Optional[list[str]]
    ) -> str:
        """
        افزودن ورودی دانش پایه به کالکشن مشترک با chunking.
        """
        if not content or not content.strip():
            raise ValueError("محتوای خالی قابل قبول نیست")

        # تقسیم متن به chunks برای بهبود جستجو
        text_splitter = SentenceSplitter(
            chunk_size=512,
            chunk_overlap=50,
            separator=" ",
        )
        
        # استفاده از LlamaIndex Document برای chunking
        doc = Document(text=content)
        nodes = text_splitter.get_nodes_from_documents([doc])
        
        # ذخیره هر chunk به صورت جداگانه
        chunk_ids = []
        chunk_documents = []
        chunk_metadatas = []
        
        base_metadata = {
            "type": "knowledge_base",
            "national_id": "system",
            "source": source or "",
            "tags": ",".join(tags) if tags else "",
        }
        
        for i, node in enumerate(nodes):
            # فیلتر کردن chunks خیلی کوچک (کمتر از 50 کاراکتر)
            if len(node.text.strip()) < 50:
                continue
                
            chunk_id = str(uuid.uuid4())
            chunk_ids.append(chunk_id)
            chunk_documents.append(node.text)
            
            # اضافه کردن اطلاعات chunk به metadata
            chunk_metadata = base_metadata.copy()
            chunk_metadata["chunk_index"] = str(i)
            chunk_metadata["total_chunks"] = str(len(nodes))
            chunk_metadatas.append(chunk_metadata)
        
        # ذخیره همه chunks
        if chunk_documents:
            cls._collection.add(
                documents=chunk_documents,
                metadatas=chunk_metadatas,
                ids=chunk_ids,
            )

        # ایندکس باید آماده باشد تا retrieval انجام شود
        cls.initialize_index()
        # برگرداندن اولین chunk_id به عنوان record_id اصلی
        return chunk_ids[0] if chunk_ids else str(uuid.uuid4())

    @classmethod
    def search_similar(
        cls, query: str, national_id: str, top_k: int = 5
    ) -> Tuple[str, float]:
        """
        جستجوی گفتگوهای کاربر با فیلتر national_id.
        """
        start_time = time.time()
        results = cls._collection.query(
            query_texts=[query],
            n_results=top_k,
            where={"national_id": national_id},
        )
        execution_time = time.time() - start_time

        if results and results.get("documents") and results["documents"][0]:
            found_texts = results["documents"][0]
            return "\n---\n".join(found_texts), execution_time

        return "", execution_time

    @classmethod
    def get_stats(cls):
        all_docs = cls._collection.get()
        total = len(all_docs.get("ids", []))
        kb_count = 0
        conv_count = 0
        for meta in all_docs.get("metadatas", []):
            if not meta:
                continue
            if meta.get("type") == "knowledge_base":
                kb_count += 1
            else:
                conv_count += 1
        return {
            "total_documents": total,
            "knowledge_base": kb_count,
            "conversations": conv_count,
        }

    @classmethod
    def clear(cls, clear_type: str = "all") -> int:
        all_docs = cls._collection.get()
        ids_to_delete = []

        if clear_type == "all":
            ids_to_delete = all_docs.get("ids", [])
        else:
            metas = all_docs.get("metadatas", [])
            ids = all_docs.get("ids", [])
            for i, meta in enumerate(metas):
                doc_type = (meta or {}).get("type", "conversation")
                if clear_type == "knowledge_base" and doc_type == "knowledge_base":
                    ids_to_delete.append(ids[i])
                elif clear_type == "conversations" and doc_type != "knowledge_base":
                    ids_to_delete.append(ids[i])

        if ids_to_delete:
            cls._collection.delete(ids=ids_to_delete)
        return len(ids_to_delete)

    @classmethod
    def search_all(cls, query: str, top_k: int = 5):
        results = cls._collection.query(query_texts=[query], n_results=top_k)
        documents = []
        if results and results.get("documents") and results["documents"][0]:
            metadatas = results.get("metadatas", [[]])[0] if results.get("metadatas") else []
            ids = results.get("ids", [[]])[0] if results.get("ids") else []
            for i, doc in enumerate(results["documents"][0]):
                doc_info = {
                    "content": doc,
                    "id": ids[i] if i < len(ids) else None,
                    "metadata": metadatas[i] if i < len(metadatas) else {},
                }
                documents.append(doc_info)
        return documents

    @classmethod
    def search_knowledge_base(cls, query: str, top_k: int = 5) -> tuple[str, float]:
        """
        Search in knowledge base (not user-specific).
        Returns: (results_string, execution_time_in_seconds)
        """
        start_time = time.time()
        results = cls._collection.query(
            query_texts=[query],
            n_results=top_k,
            where={"type": "knowledge_base"},
        )
        execution_time = time.time() - start_time

        if results and results.get("documents") and results["documents"][0]:
            found_texts = results["documents"][0]
            return "\n---\n".join(found_texts), execution_time

        return "", execution_time

