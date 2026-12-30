import logging
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
SAMPLES_DIR = DATA_DIR / "samples"
GRAPH_PATH = DATA_DIR / "graph.json"
CHUNKS_PATH = DATA_DIR / "chunks.jsonl"
INDEX_META_PATH = DATA_DIR / "index_meta.json"

DATABASE_URL = os.getenv("DATABASE_URL") or f"sqlite:///{(DATA_DIR / 'biocuration.db').as_posix()}"
QDRANT_URL = os.getenv("QDRANT_URL", "")
QDRANT_PATH = str(DATA_DIR / "qdrant_local")
COLLECTION = "biocuration"

OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1"
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
MODEL_NAME = os.getenv("MODEL_NAME", "")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL") or "http://localhost:11434/v1"

# auto | st | hash. "hash" needs no model download, it is only good for smoke tests
EMBED_BACKEND = os.getenv("EMBED_BACKEND", "auto")
EMBED_MODELS = ["pritamdeka/S-PubMedBert-MS-MARCO", "sentence-transformers/all-MiniLM-L6-v2"]
USE_RERANKER = os.getenv("USE_RERANKER", "0") == "1"
RERANK_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"

# Refusal thresholds on the best dense cosine score. These are starting guesses,
# not tuned values. Cosine scales differ a lot between embedders.
MIN_DENSE_SCORE = {"st": 0.35, "hash": 0.10}
# and this share of the question's content words has to appear in the retrieved text
MIN_TERM_OVERLAP = 0

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
