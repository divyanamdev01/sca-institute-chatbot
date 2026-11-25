import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from datetime import datetime, date 


def load_website(url):
    response = requests.get(url, timeout=20)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    for tag in soup(["script", "style", "nav", "footer"]):
        tag.decompose()

    text = soup.get_text(separator="\n", strip=True)
    return text

def get_website_links(url):
    response = requests.get(url, timeout=20)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    base_domain = urlparse(url).netloc
    links = set()

    for tag in soup.find_all("a", href=True):
        full_url = urljoin(url, tag["href"])
        parsed_url = urlparse(full_url)

        if (
            parsed_url.scheme in ("http", "https")
            and parsed_url.netloc == base_domain):
            path = parsed_url.path.rstrip("/")

            clean_url = parsed_url._replace(
                path=path,
                fragment=""
            ).geturl()

            if not path:
                clean_url = parsed_url._replace(
                    path="/",
                    fragment=""
                ).geturl()

            links.add(clean_url)

    return sorted(links)

# def load_pdf(file_path):
#     loader = PyPDFLoader(file_path)
#     documents = loader.load()

#     return documents


def load_upcoming_batches():

    api_url = "https://hiringplatform-production-0bd1.up.railway.app/api/v1/courses/upcomming"

    response = requests.get(api_url, timeout=20)
    response.raise_for_status()

    batches = response.json()

    batch_documents = []

    print("Total API Batches:", len(batches))

    for index, batch in enumerate(batches, start=1):

        starting_date = batch.get("startingDate")

        print(
            "Batch:",
            batch.get("batchName"),
            "| Starting Date:",
            starting_date
        )

        if starting_date:
            batch_date = datetime.strptime(
                starting_date, "%Y-%m-%d"
            ).date()

            if batch_date < date.today():
                print("Skipping past batch:", batch.get("batchName"))
                continue

        batch_name = batch.get("batchName", "N/A")

        batch_text = f"""
                    Batch Number: {index}
                    Batch Name: {batch_name}
                    Starting Date: {starting_date}
                    Time: {batch.get('time', 'N/A')}
                    Instructor: {batch.get('instructorName', 'N/A')}
                    Mode: {batch.get('mode', 'N/A')}
                    Registration Link: {batch.get('zoomRegistrationLink', 'N/A')}
"""

        batch_documents.append({
            "content": batch_text,
            "source": api_url,
            "batch_name": batch_name
        })

    print("Future Batches:", len(batch_documents))

    return batch_documents




def load_all_website_data(base_url):
    all_data = []
    seen_urls = set()

    # 1. Extract all website pages
    urls = get_website_links(base_url)

    for url in urls:
        try:
            # Normalize URL
            parsed_url = urlparse(url)
            normalized_url = parsed_url._replace(
                path=parsed_url.path.rstrip("/") or "/",
                fragment=""
            ).geturl()

            if normalized_url in seen_urls:
                continue

            seen_urls.add(normalized_url)

            text = load_website(normalized_url)

            if text.strip():
                all_data.append({
                    "content": text,
                    "source": normalized_url
                })

                print(f"Loaded: {normalized_url}")

        except Exception as e:
            print(f"Error loading {url}: {e}")

    # 2. Extract Upcoming Batches API data
    try:
        upcoming_batches = load_upcoming_batches()
        all_data.extend(upcoming_batches)
        print(f"Loaded {len(upcoming_batches)} upcoming batches.")

    except Exception as e:
        print(f"Error loading batches: {e}")

    return all_data


def convert_to_documents(all_data):
    documents = []

    for item in all_data:

        source = item["source"]

        metadata = {
            "source": source,
            "category": "general",
            'batch_name': "",
            "course_name": ""
        }

        if "/course-details/" in source:
            metadata["category"] = "course"

            course_slug = source.rstrip("/").split("/")[-1]

            metadata["course_name"] = (
                course_slug.replace("-", " ").title()
            )

        elif "upcomming" in source:
            metadata["category"] = "upcoming_batches"
            metadata["batch_name"] = item.get("batch_name", "")

        document = Document(
            page_content=item["content"],
            metadata=metadata
        )

        documents.append(document)

    return documents

def split_documents(documents):

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        separators=["\n\n", "\n", " ", ""]
    )

    chunks = text_splitter.split_documents(documents)

    for index, chunk in enumerate(chunks):
        chunk.metadata["chunk_index"] = index

    return chunks

if __name__ == "__main__":

    batches = load_upcoming_batches()

    print("Total Upcoming Batches:", len(batches))

    for batch in batches:
        print("Batch Name:", batch["batch_name"])
        print(batch["content"])
        print("-" * 50)