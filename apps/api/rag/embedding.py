"""Phase 4 - embedding: sentence-transformers + persistent Chroma."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from apps.api.config import (
    BUILD_MANIFEST_PATH,
    CHROMA_COLLECTION,
    CHROMA_DIR,
    CHUNKS_PATH,
    EMBEDDING_MODEL,
)

BATCH_SIZE = 32
UPSERT_BATCH = 64
DIMENSION = 384
_METADATA_TYPES = (str, int, float, bool)


class EmbeddingError(RuntimeError):
    """Raised when the index cannot be built or read."""


_model = None


def get_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer

        _model = SentenceTransformer(EMBEDDING_MODEL, device="cpu")
        _model.eval()
    return _model


def model_revision(model) -> str:
    candidates = [
        getattr(model, "_model_card_vars", {}).get("revision") if model else None,
        getattr(getattr(model, "_model_config", None), "revision", None),
    ]
    try:
        candidates.append(model[0].auto_model.config._commit_hash)
    except Exception:
        pass
    try:
        candidates.append(model.tokenizer.init_kwargs.get("_commit_hash"))
    except Exception:
        pass
    for candidate in candidates:
        if candidate:
            return str(candidate)
    return "main"


def embed_texts(texts: Iterable[str]) -> list[list[float]]:
    model = get_model()
    vectors = model.encode(
        list(texts),
        batch_size=BATCH_SIZE,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False,
    )
    return vectors.tolist()


def get_client():
    import chromadb
    from chromadb.config import Settings

    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(
        path=str(CHROMA_DIR),
        settings=Settings(anonymized_telemetry=False, allow_reset=True),
    )


def get_collection(create: bool = False):
    client = get_client()
    if create:
        try:
            client.delete_collection(CHROMA_COLLECTION)
        except Exception:
            pass
        return client.get_or_create_collection(
            name=CHROMA_COLLECTION,
            metadata={"hnsw:space": "cosine"},
        )
    try:
        return client.get_collection(CHROMA_COLLECTION)
    except Exception as error:
        raise EmbeddingError(
            f"collection {CHROMA_COLLECTION} is not built; run scripts/build_index.py"
        ) from error


def collection_count() -> int:
    try:
        return int(get_collection().count())
    except Exception:
        return 0


def read_chunks(path: Path = CHUNKS_PATH) -> list[dict[str, Any]]:
    if not path.exists():
        raise EmbeddingError(f"{path} not found; run scripts/chunk.py first")
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def validate_metadata(chunk: dict[str, Any]) -> dict[str, Any]:
    metadata: dict[str, Any] = {}
    for key, value in chunk.items():
        if key == "text":
            continue
        if value is None:
            continue
        if not isinstance(value, _METADATA_TYPES):
            raise EmbeddingError(
                f"{chunk['chunk_id']}: unsupported metadata type for {key}"
            )
        if isinstance(value, str) and not value:
            continue
        metadata[key] = value
    for required in (
        "chunk_id",
        "doc_id",
        "source_url",
        "source_title",
        "fetched_at",
        "doc_type",
        "chunk_type",
        "section",
        "char_count",
        "derived",
    ):
        if required not in metadata:
            raise EmbeddingError(
                f"{chunk.get('chunk_id', '?')}: missing metadata {required}"
            )
    return metadata


def corpus_sha256(path: Path = CHUNKS_PATH) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_index(path: Path = CHUNKS_PATH) -> dict[str, Any]:
    chunks = read_chunks(path)
    if not chunks:
        raise EmbeddingError("no chunks to embed")
    collection = get_collection(create=True)

    for start in range(0, len(chunks), UPSERT_BATCH):
        batch = chunks[start : start + UPSERT_BATCH]
        texts = [chunk["text"] for chunk in batch]
        vectors = embed_texts(texts)
        collection.upsert(
            ids=[chunk["chunk_id"] for chunk in batch],
            documents=texts,
            embeddings=vectors,
            metadatas=[validate_metadata(chunk) for chunk in batch],
        )

    model = get_model()
    manifest = {
        "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "model": EMBEDDING_MODEL,
        "model_revision": model_revision(model),
        "dimension": DIMENSION,
        "chunk_count": len(chunks),
        "corpus_sha256": corpus_sha256(path),
        "collection": CHROMA_COLLECTION,
    }
    BUILD_MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    BUILD_MANIFEST_PATH.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return manifest


def read_build_manifest() -> dict[str, Any] | None:
    if not BUILD_MANIFEST_PATH.exists():
        return None
    try:
        return json.loads(BUILD_MANIFEST_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def index_status() -> dict[str, Any]:
    manifest = read_build_manifest()
    count = collection_count()
    corpus_date = None
    if manifest and manifest.get("built_at"):
        corpus_date = str(manifest["built_at"])[:10]
    return {
        "model_loaded": count > 0,
        "index_count": count,
        "corpus_date": corpus_date,
    }
