import os
from pathlib import Path
from dotenv import load_dotenv
from qdrant_client import QdrantClient,models
from langchain_qdrant import QdrantVectorStore
import uuid
from app.rag.loaders import (
    load_all_website_data,
    convert_to_documents,
    split_documents
)
from app.rag.embedding import embeddings
from qdrant_client.models import Filter, FieldCondition, MatchValue


load_dotenv(Path(__file__).resolve().parents[3] / ".env")

client = QdrantClient(
    url=os.getenv("QDRANT_URL"),
    api_key=os.getenv("QDRANT_API_KEY"),
    timeout=120  # Set a timeout of 30 seconds
)

COLLECTION_NAME = "scalive_knowledge"


def create_collection(reset=False):

    if client.collection_exists(COLLECTION_NAME):

        if reset:
            print("Deleting old collection...")
            client.delete_collection(COLLECTION_NAME)

            print("Creating new collection...")

        else:
            print("Collection already exists!")
            return

    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=models.VectorParams(
            size=1536,
            distance=models.Distance.COSINE
        )
    )

    print("Collection created successfully!")

def store_chunks():

    # Load and process website data
    all_data = load_all_website_data("https://scalive.in")

    documents = convert_to_documents(all_data)

    chunks = split_documents(documents)

    print("Total chunks:", len(chunks))

    vector_store = QdrantVectorStore(
        client=client,
        collection_name=COLLECTION_NAME,
        embedding=embeddings
    )

    batch_size = 10

    for i in range(0, len(chunks), batch_size):

        batch = chunks[i:i + batch_size]

        ids = [
            str(uuid.uuid5(
                uuid.NAMESPACE_URL,
                chunk.metadata["source"]
                + str(chunk.metadata["chunk_index"])
                + chunk.page_content
            ))
            for chunk in batch
        ]

        vector_store.add_documents(
            documents=batch,
            ids=ids
        )

        print(
            f"Stored {min(i + batch_size, len(chunks))}/{len(chunks)} chunks"
        )
   

    print("All chunks stored successfully!")

def delete_old_upcoming_batches():

    client.delete(
        collection_name=COLLECTION_NAME,
        points_selector=Filter(
            must=[
                FieldCondition(
                    key="metadata.category",
                    match=MatchValue(value="upcoming_batches")
                )
            ]
        )
    )

    print("Old upcoming batch records deleted successfully!")

if __name__ == "__main__":

    # Normal execution: existing collection safe rahegi
    create_collection(reset=False)  # Set reset=True to delete and recreate the collection

    delete_old_upcoming_batches()

    # Store or update chunks
    store_chunks()

    # Display total points
    total_points = client.count(
        collection_name=COLLECTION_NAME,
        exact=True
    ).count

    print("Total points:", total_points)
    print("Collections:", client.get_collections())