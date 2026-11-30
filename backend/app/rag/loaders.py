import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from datetime import datetime, date 
from collections import deque
import time

def load_website(url):
    """Load and extract meaningful text from a website page."""

    response = requests.get(
        url,
        timeout=30,
        headers={
            "User-Agent": "Mozilla/5.0"
        }
    )

    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    # Remove unwanted elements
    for tag in soup([
        "script",
        "style",
        "nav",
        "footer",
        "header",
        "noscript"
    ]):
        tag.decompose()

    # Extract visible text
    page_text = soup.get_text(
        separator="\n",
        strip=True
    )

    # Remove empty lines
    lines = [
        line.strip()
        for line in page_text.splitlines()
        if line.strip()
    ]

    return "\n".join(lines)






def get_website_links(url):
    """Discover valid internal SCA website pages."""

    base_domain = urlparse(url).netloc

    excluded_paths = {
        "/course",
        "/courses",
        "/upcoming-batches"
    }

    visited = set()
    valid_urls = set()
    queue = deque([url])

    MAX_PAGES = 500

    while queue:

        current_url = queue.popleft()

        parsed = urlparse(current_url)

        normalized_url = parsed._replace(
            path=parsed.path.rstrip("/") or "/",
            fragment="",
            query=""
        ).geturl()

        if normalized_url in visited:
            continue

        if parsed.path.rstrip("/") in excluded_paths:
            continue

        if len(visited) >= MAX_PAGES:
            raise Exception(
                "Maximum page limit reached. Crawl incomplete."
            )

        visited.add(normalized_url)

        # Request with retries
        response = None
        skip_page = False

        for attempt in range(3):

            try:
                response = requests.get(
                    normalized_url,
                    timeout=30,
                    headers={
                        "User-Agent": "Mozilla/5.0"
                    }
                )

                response.raise_for_status()
                break

            except requests.RequestException as e:

                # Skip 404 pages
                if (
                    isinstance(e, requests.HTTPError)
                    and e.response is not None
                    and e.response.status_code == 404
                ):
                    print(f"Skipping 404 page: {normalized_url}")
                    skip_page = True
                    break

                if attempt == 2:
                    raise Exception(
                        f"Crawl incomplete. Could not access "
                        f"{normalized_url}: {e}"
                    ) from e

                print(
                    f"Retry {attempt + 1}/3: {normalized_url}"
                )

                time.sleep(3)

        if skip_page:
            continue

        # Skip external redirects
        final_url = urlparse(response.url)

        if final_url.netloc != base_domain:
            print(
                f"Skipping external redirect: {normalized_url}"
            )
            continue

        valid_urls.add(normalized_url)

        soup = BeautifulSoup(
            response.text,
            "html.parser"
        )

        # Discover internal links
        for tag in soup.find_all("a", href=True):

            full_url = urljoin(
                normalized_url,
                tag["href"]
            )

            parsed_link = urlparse(full_url)

            if (
                parsed_link.scheme in ("http", "https")
                and parsed_link.netloc == base_domain
            ):

                clean_url = parsed_link._replace(
                    path=parsed_link.path.rstrip("/") or "/",
                    query="",
                    fragment=""
                ).geturl()

                if (
                    parsed_link.path.rstrip("/") not in excluded_paths
                    and clean_url not in visited
                ):
                    queue.append(clean_url)

    print("Total valid website pages:", len(valid_urls))

    return sorted(valid_urls)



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

    # Discover website pages
    urls = get_website_links(base_url)

    if not urls:
        raise Exception("Website pages could not be discovered.")

    failed_urls = []

    for url in urls:
        try:
            parsed_url = urlparse(url)

            normalized_url = parsed_url._replace(
                path=parsed_url.path.rstrip("/") or "/",
                fragment=""
            ).geturl()

            if normalized_url in seen_urls:
                continue

            seen_urls.add(normalized_url)

            text = load_website(normalized_url)

            if not text.strip():
                raise Exception("Page content is empty.")

            all_data.append({
                "content": text,
                "source": normalized_url
            })

            print(f"Loaded: {normalized_url}")

        except Exception as e:
            print(f"Error loading {url}: {e}")
            failed_urls.append(url)

    # Do not continue with an incomplete crawl
    if failed_urls:
        raise Exception(
            f"Crawl incomplete. {len(failed_urls)} pages failed. "
            "Existing Qdrant data must be preserved."
        )

    if not all_data:
        raise Exception("No website content was collected.")

    print(f"Successfully loaded {len(all_data)} website pages.")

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

    print("\nTesting website crawling...")

    try:
        urls = get_website_links("https://scalive.in")

        print("\nTotal pages discovered:", len(urls))

        for url in urls:
            print(url)

    except Exception as e:
        print("\nCrawling failed:", e)