"""Phase 4 CLI - embed chunks into the persistent Chroma collection."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from apps.api.rag.embedding import (  # noqa: E402
    EmbeddingError,
    build_index,
    get_collection,
)


def main() -> int:
    try:
        manifest = build_index()
    except EmbeddingError as error:
        print(f"INDEX FAILED: {error}", file=sys.stderr)
        return 1
    collection = get_collection()
    print(
        f"indexed {manifest['chunk_count']} chunks "
        f"dim={manifest['dimension']} count={collection.count()}"
    )
    print(f"model={manifest['model']} revision={manifest['model_revision']}")
    print(f"corpus_sha256={manifest['corpus_sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
