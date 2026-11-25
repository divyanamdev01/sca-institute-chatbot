
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.rag.loaders import (
    load_all_website_data,
    convert_to_documents,
    split_documents
)

base_url = "https://scalive.in"

try:
    # Step 1: Load website and API data
    all_data = load_all_website_data(base_url)

    for item in all_data:
        if "course" in item["content"].lower():
            print("\nSOURCE:", item["source"])
            print(item["content"][:2000])

    # Step 2: Convert into LangChain Documents
    documents = convert_to_documents(all_data)

    # Step 3: Split documents into chunks
    chunks = split_documents(documents)

    print("\n========== CHUNKING SUMMARY ==========")
    print("Total Documents:", len(documents))
    print("Total Chunks:", len(chunks))

    for index, chunk in enumerate(chunks[:5], start=1):
        print(f"\nChunk {index}")
        print("Source:", chunk.metadata["source"])
        print("Characters:", len(chunk.page_content))
        print("Content:", chunk.page_content[:300])
    print("\n========== DATA SUMMARY ==========")

    total_characters = sum(
        len(doc.page_content) for doc in documents
    )

    print("Total Documents:", len(documents))
    print("Total Characters:", total_characters)
    print("Total Chunks:", len(chunks))

    print("\n========== PAGE-WISE SUMMARY ==========")

    for doc in documents:
        print(
            doc.metadata["source"],
            ":", len(doc.page_content), "characters"
        )

except Exception as e:
    print("Error:", e)
