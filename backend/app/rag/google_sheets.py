
import csv
import io
import time
import requests

SHEET_ID = "1H2h-Ov812RpP7iX8gMnEQrCsB4Zw6QPfZYaExxBcbeU"
GID = "0"

SHEET_URL = (
    f"https://docs.google.com/spreadsheets/d/{SHEET_ID}"
    f"/export?format=csv&gid={GID}"
)

CACHE_DURATION = 120  # 2 minutes

_cached_batches = None
_last_fetch_time = 0


def get_batches():

    global _cached_batches, _last_fetch_time

    current_time = time.time()

    # Return cached data if still valid
    if (
        _cached_batches is not None
        and current_time - _last_fetch_time < CACHE_DURATION
    ):
        return _cached_batches

    try:
        response = requests.get(SHEET_URL, timeout=15)
        response.raise_for_status()

        reader = csv.DictReader(io.StringIO(response.text))

        batches = []

        for row in reader:

            batch = {
                key.strip().casefold(): (value or "").strip()
                for key, value in row.items()
                if key
            }

            batches.append(batch)

        _cached_batches = batches
        _last_fetch_time = current_time

        print("Google Sheet batches fetched:", len(batches))

        return batches

    except requests.RequestException as error:

        print("Google Sheet fetch error:", error)

        if _cached_batches is not None:
            return _cached_batches

        return []

def get_batches_context():

    batches = get_batches()

    if not batches:
        return ""

    context = "Current batch information from SCA Google Sheet:\n\n"

    for batch in batches:

        # Remove invisible characters from batch names
        batch_name = "".join(
            char for char in batch.get("batch name", "")
            if char.isprintable()
        ).strip()

        context += (
            f"Batch Name: {batch_name}\n"
            f"Start Date: {batch.get('start date', 'Not specified') or 'Not specified'}\n"
            f"Time: {batch.get('time', 'Not specified')}\n"
            f"Instructor: {batch.get('instructor', 'Not specified')}\n"
            f"Mode: {batch.get('mode', 'Not specified')}\n"
            f"Status: {batch.get('status', 'Not specified')}\n\n"
        )

    return context


def get_filtered_batches_context(question):

    batches = get_batches()

    question_lower = question.casefold()

    if "upcoming" in question_lower or "upcomming" in question_lower:
        selected_status = "upcoming"

    elif "running" in question_lower or "currently" in question_lower:
        selected_status = "running"

    else:
        selected_status = None

    if selected_status:
        batches = [
            batch for batch in batches
            if batch.get("status", "").strip().casefold() == selected_status
        ]

    context = "Batch information from SCA Google Sheet:\n\n"

    for batch in batches:

        batch_name = "".join(
            char for char in batch.get("batch name", "")
            if char.isprintable()
        ).strip()

        context += (
            f"Batch Name: {batch_name}\n"
            f"Start Date: {batch.get('start date', '') or 'Not specified'}\n"
            f"Time: {batch.get('time', '')}\n"
            f"Instructor: {batch.get('instructor', '')}\n"
            f"Mode: {batch.get('mode', '')}\n"
            f"Status: {batch.get('status', '')}\n\n"
        )

    return context
