import json
import hashlib
from pathlib import Path
import uuid
from qdrant_client.models import (
    Filter,
    FieldCondition,
    MatchValue,
    PointIdsList,
    PayloadSchemaType
)
from langchain_qdrant import QdrantVectorStore
from app.rag.qdrant_db import client, COLLECTION_NAME
from app.rag.loaders import convert_to_documents, split_documents
from app.rag.embedding import embeddings



# JSON state file location
BASE_DIR = Path(__file__).resolve().parents[2]
STATE_DIR = BASE_DIR / "data"
STATE_FILE = STATE_DIR / "website_state.json"


def get_content_hash(content):
    """Generate SHA-256 hash of website content."""
    return hashlib.sha256(
        content.encode("utf-8")
    ).hexdigest()


def load_website_state():
    """Load previously saved website hashes."""

    if not STATE_FILE.exists():
        return {"pages": {}}

    with open(STATE_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def save_website_state(state):
    """Save website hashes safely to JSON."""

    STATE_DIR.mkdir(parents=True, exist_ok=True)

    temp_file = STATE_FILE.with_suffix(".tmp")

    with open(temp_file, "w", encoding="utf-8") as file:
        json.dump(state, file, indent=4)

    temp_file.replace(STATE_FILE)


def detect_website_changes(current_data, old_state):
    """Identify new, updated and unchanged website pages."""

    old_pages = old_state.get("pages", {})

    new_pages = {}
    updated_pages = []
    new_page_urls = []
    unchanged_pages = []

    for page in current_data:
        url = page["source"]
        content = page["content"]

        current_hash = get_content_hash(content)

        new_pages[url] = current_hash

        old_hash = old_pages.get(url)

        if old_hash is None:
            new_page_urls.append(url)

        elif old_hash != current_hash:
            updated_pages.append(url)

        else:
            unchanged_pages.append(url)

    deleted_pages = [
        url for url in old_pages
        if url not in new_pages
    ]

    return {
        "new_pages": new_page_urls,
        "updated_pages": updated_pages,
        "unchanged_pages": unchanged_pages,
        "deleted_pages": deleted_pages,
        "new_state": {"pages": new_pages}
    }

def ensure_source_index():
    """Create keyword index for filtering website pages."""

    client.create_payload_index(
        collection_name=COLLECTION_NAME,
        field_name="metadata.source",
        field_schema=PayloadSchemaType.KEYWORD,
        wait=True
    )

    print("Qdrant metadata.source index is ready.")
    
def get_existing_page_ids(url):
    """Get all existing Qdrant point IDs for one website page."""

    page_filter = Filter(
        must=[
            FieldCondition(
                key="metadata.source",
                match=MatchValue(value=url)
            )
        ]
    )

    existing_ids = []
    offset = None

    while True:
        points, next_offset = client.scroll(
            collection_name=COLLECTION_NAME,
            scroll_filter=page_filter,
            limit=100,
            offset=offset,
            with_payload=False,
            with_vectors=False
        )

        existing_ids.extend(point.id for point in points)

        if next_offset is None:
            break

        offset = next_offset

    return existing_ids


def update_page_in_qdrant(page):
    """Add or update one website page without leaving stale chunks."""

    url = page["source"]

    # Prepare fresh chunks
    documents = convert_to_documents([page])
    chunks = split_documents(documents)

    if not chunks:
        raise Exception(f"No chunks generated for {url}")

    # Generate deterministic IDs
    new_ids = [
        str(uuid.uuid5(
            uuid.NAMESPACE_URL,
            chunk.metadata["source"]
            + str(chunk.metadata["chunk_index"])
            + chunk.page_content
        ))
        for chunk in chunks
    ]

    # Get old IDs before updating
    old_ids = get_existing_page_ids(url)

    vector_store = QdrantVectorStore(
        client=client,
        collection_name=COLLECTION_NAME,
        embedding=embeddings
    )

    # Store fresh chunks first
    vector_store.add_documents(
        documents=chunks,
        ids=new_ids
    )

    # Delete only old chunks that are no longer needed
    stale_ids = list(set(old_ids) - set(new_ids))

    if stale_ids:
        client.delete(
            collection_name=COLLECTION_NAME,
            points_selector=PointIdsList(points=stale_ids),
            wait=True
        )

    print(f"Updated page: {url}")
    print(f"Stored chunks: {len(chunks)}")
    print(f"Removed old chunks: {len(stale_ids)}")




def delete_page_from_qdrant(url):
    """Delete all Qdrant chunks belonging to a removed website page."""

    old_ids = get_existing_page_ids(url)

    if not old_ids:
        print(f"No existing records found for: {url}")
        return

    client.delete(
        collection_name=COLLECTION_NAME,
        points_selector=PointIdsList(points=old_ids),
        wait=True
    )

    print(f"Deleted page: {url}")
    print(f"Removed chunks: {len(old_ids)}")



def monitor_website():
    """Check website changes and update Qdrant incrementally."""

    from app.rag.loaders import load_all_website_data

    print("\nStarting website monitoring...")

    # Ensure Qdrant source index exists
    ensure_source_index()

    # 1. Load website pages
    current_data = load_all_website_data("https://scalive.in")

    # 2. Load previous state
    old_state = load_website_state()

    # 3. Detect changes
    changes = detect_website_changes(current_data, old_state)

    print("\nWebsite Change Report")
    print("New pages:", len(changes["new_pages"]))
    print("Updated pages:", len(changes["updated_pages"]))
    print("Unchanged pages:", len(changes["unchanged_pages"]))
    print("Deleted pages:", len(changes["deleted_pages"]))

    # 4. Process new and updated pages
    pages_by_url = {
        page["source"]: page
        for page in current_data
    }

    for url in changes["new_pages"]:
        update_page_in_qdrant(pages_by_url[url])

    for url in changes["updated_pages"]:
        update_page_in_qdrant(pages_by_url[url])

    # 5. Remove deleted pages
    for url in changes["deleted_pages"]:
        delete_page_from_qdrant(url)

    # 6. Save state only after all operations succeed
    save_website_state(changes["new_state"])

    print("\nWebsite monitoring completed successfully!")
