"""Phase 2 CLI - load the six allowlisted pages into documents.jsonl."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from apps.api.config import ALLOWED_SOURCES, CORE_FACTS, DOCUMENTS_PATH
from apps.api.rag.loading import (
    LoadError,
    build_manifest_entries,
    load_documents,
    newest_snapshot,
    write_documents,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument(
        "--refresh", action="store_true", help="fetch fresh snapshots from the web"
    )
    source.add_argument(
        "--from-snapshot",
        action="store_true",
        help="re-parse the newest local snapshot (idempotent)",
    )
    args = parser.parse_args()
    refresh = bool(args.refresh or not args.from_snapshot)

    try:
        documents = load_documents(ALLOWED_SOURCES, refresh=refresh)
    except LoadError as error:
        print(f"LOAD FAILED: {error}", file=sys.stderr)
        return 1

    snapshots = {
        document["doc_id"]: newest_snapshot(document["doc_id"])[1]
        for document in documents
    }
    write_documents(documents, build_manifest_entries(documents, snapshots))

    print(f"documents: {len(documents)}/6")
    for document in documents:
        facts = document["facts"]
        found = [key for key in CORE_FACTS if facts.get(key)]
        chars = sum(len(section["text"]) for section in document["sections"])
        print(
            f"  {document['doc_id']:<18} type={document['doc_type']:<9} "
            f"facts={len(found)} sections={len(document['sections'])} chars={chars}"
        )
    print(f"wrote {DOCUMENTS_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
