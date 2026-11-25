from app.rag.qdrant_config import client, COLLECTION_NAME
from qdrant_client.models import Filter, FieldCondition, MatchValue

points, _ = client.scroll(
    collection_name=COLLECTION_NAME,
    scroll_filter=Filter(
        must=[
            FieldCondition(
                key="metadata.category",
                match=MatchValue(value="upcoming_batches")
            )
        ]
    ),
    limit=100,
    with_payload=True,
    with_vectors=False
)

print("Upcoming Batch Records:", len(points))

for point in points:

    print("\nPoint ID:", point.id)
    print("Metadata:", point.payload.get("metadata"))
    print("Content:", point.payload.get("page_content"))
    print("-" * 50)