import os
from pathlib import Path
from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.models import PayloadSchemaType


load_dotenv(Path(__file__).resolve().parents[3] / ".env")

client = QdrantClient(
    url=os.getenv("QDRANT_URL"),
    api_key=os.getenv("QDRANT_API_KEY")
)

COLLECTION_NAME = "scalive_knowledge"

# Create payload index for category
client.create_payload_index(
    collection_name=COLLECTION_NAME,
    field_name="metadata.category",
    field_schema=PayloadSchemaType.KEYWORD
)

# Create payload index for course name
client.create_payload_index(
    collection_name=COLLECTION_NAME,
    field_name="metadata.course_name",
    field_schema=PayloadSchemaType.KEYWORD
)

# Create payload index for batch name
client.create_payload_index(
    collection_name=COLLECTION_NAME,
    field_name="metadata.batch_name",
    field_schema=PayloadSchemaType.KEYWORD
)
print("Qdrant payload indexes created successfully!")