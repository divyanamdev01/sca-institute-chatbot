import os
from pathlib import Path
from dotenv import load_dotenv

from langchain_openai import OpenAIEmbeddings


load_dotenv(Path(__file__).resolve().parents[3] / ".env")

embeddings = OpenAIEmbeddings(
    model="text-embedding-3-small",
    api_key=os.getenv("OPENAI_API_KEY"))


# Generates an embedding vector for a single text input..
def generate_embedding(text):
    return embeddings.embed_query(text)


# Generates embedding vectors for multiple text inputs in a single API call.
def generate_embeddings(texts):
    return embeddings.embed_documents(texts)



# Testing
if __name__ == "__main__":
    sample_text = "This is my institute website chatbot project."

    embedding = generate_embedding(sample_text)

    print("Embedding generated successfully!")
    print("Embedding dimensions:", len(embedding))
    print("First 5 values:", embedding[:5])
