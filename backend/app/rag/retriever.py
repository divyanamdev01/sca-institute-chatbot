
from app.rag.embedding import generate_embedding
from app.rag.qdrant_config import client, COLLECTION_NAME

from qdrant_client.models import (
    Filter,
    FieldCondition,
    MatchValue,
    MatchAny
)


# Alternate names for courses
COURSE_ALIASES = {
    "core java": "Core Java Development",
    "java full stack": "Java Full Stack",
    "dsa in java": "Data Structure Algorithm In Java",
    "data structures and algorithms in java": "Data Structure Algorithm In Java",

    "python development": "Python Development",
    "python full stack": "Python Full Stack",
    "python with genai": "Python With Generative Ai",
    "python with generative ai": "Python With Generative Ai",

    "c programming": "C Programming",
    "cpp programming": "Cpp Programming",
    "c++ programming": "Cpp Programming",
    "dsa in cpp": "Data Structure Algorithm In Cpp",
    "dsa in c++": "Data Structure Algorithm In Cpp",

    "mern": "Mern Full Stack",
    "mern stack": "Mern Full Stack",
    "react": "Reactjs Development",
    "reactjs": "Reactjs Development",
    "hibernate": "Hibernate Development",
    "oracle": "Oracle Database"
}


# Identify category from user question
def detect_category(question):

    question_lower = question.casefold()

    upcoming_keywords = [
        "upcoming",
        "upcomming",
        "upcoming batch",
        "upcoming batches",
        "upcomming batch",
        "new batch",
        "next batch",
        "batch starting",
        "batch schedule",
        "batch timing",
        "batch date",
        "registration"
    ]

    for keyword in upcoming_keywords:
        if keyword in question_lower:
            return "upcoming_batches"

    return "general"


# Fetch available course names from Qdrant
def get_course_names():

    course_names = set()
    next_page_offset = None

    while True:

        points, next_page_offset = client.scroll(
            collection_name=COLLECTION_NAME,
            limit=100,
            offset=next_page_offset,
            with_payload=["metadata"],
            with_vectors=False
        )

        for point in points:
            metadata = point.payload.get("metadata", {})
            course_name = metadata.get("course_name")

            if course_name:
                course_names.add(course_name)

        if next_page_offset is None:
            break

    return sorted(course_names, key=len, reverse=True)


COURSE_NAMES = get_course_names()


# Identify course name from user question
def detect_course_name(question):

    question_lower = question.casefold()

    print("Question Lower:", question_lower)

    # First check exact course names
    for course_name in COURSE_NAMES:

        if course_name.casefold() in question_lower:
            print("Exact Match:", course_name)
            return course_name

    # Then check alternate course names
    for alias in sorted(COURSE_ALIASES, key=len, reverse=True):

        if alias in question_lower:
            print("Matched Alias:", alias)
            print("Mapped Course:", COURSE_ALIASES[alias])
            return COURSE_ALIASES[alias]

    print("No course match found")
    return None


# Fetch available batch names from Qdrant
def get_batch_names():

    batch_names = set()
    next_page_offset = None

    while True:

        points, next_page_offset = client.scroll(
            collection_name=COLLECTION_NAME,
            limit=100,
            offset=next_page_offset,
            with_payload=["metadata"],
            with_vectors=False
        )

        for point in points:

            metadata = point.payload.get("metadata", {})

            if metadata.get("category") == "upcoming_batches":

                batch_name = metadata.get("batch_name")

                if batch_name:
                    batch_names.add(batch_name)

        if next_page_offset is None:
            break

    return sorted(batch_names, key=len, reverse=True)


BATCH_NAMES = get_batch_names()


# Identify relevant upcoming batches
def detect_batch_names(question):

    question_lower = question.casefold()

    matched_batches = set()

    # Check complete batch names first
    for batch_name in BATCH_NAMES:

        if batch_name.casefold() in question_lower:
            matched_batches.add(batch_name)

    # Match common short names
    batch_aliases = {
        "python": ["Python with GenAI"],
        "java": ["DSA IN Java", "Java with DSA"],
        "cpp": ["C++"],
        "c++": ["C++"],
        "genai": ["GenAI", "Python with GenAI"],
        "generative ai": ["GenAI", "Python with GenAI"],
        "dsa": ["DSA IN Java"],
        "system design": ["System Design"]
    }

    for alias, batch_list in batch_aliases.items():

        if alias in question_lower:

            for batch_name in batch_list:

                if batch_name in BATCH_NAMES:
                    matched_batches.add(batch_name)

    return sorted(matched_batches)

def get_all_available_courses():

    courses = get_course_names()

    if not courses:
        return "Currently, no course information is available."

    return "Courses available at SCA:\n" + "\n".join(
        f"- {course}" for course in courses
    )



# Retrieve documents from Qdrant
def retrieve_documents(question):
    question_lower = question.casefold()

    course_listing_keywords = [
    "what courses",
    "which courses",
    "available courses",
    "list courses",
    "courses available"
    ]

    if any(keyword in question_lower for keyword in course_listing_keywords):
        return get_all_available_courses()

    query_vector = generate_embedding(question)

    print("Query embedding generated!")
    print("Embedding dimensions:", len(query_vector))

    category = detect_category(question)
    course_name = detect_course_name(question)

    # 1. Upcoming batches have priority
    if category == "upcoming_batches":

        print("Detected Category:", category)

        batch_names = detect_batch_names(question)

        if batch_names:

            print("Detected Batches:", batch_names)

            query_filter = Filter(
                must=[
                    FieldCondition(
                        key="metadata.category",
                        match=MatchValue(value="upcoming_batches")
                    ),
                    FieldCondition(
                        key="metadata.batch_name",
                        match=MatchAny(any=batch_names)
                    )
                ]
            )

        else:

            print("No specific batch detected. Retrieving all upcoming batches.")

            query_filter = Filter(
                must=[
                    FieldCondition(
                        key="metadata.category",
                        match=MatchValue(value="upcoming_batches")
                    )
                ]
            )

    # 2. Course-specific query
    elif course_name:

        category = "course"

        print("Detected Course:", course_name)

        query_filter = Filter(
            must=[
                FieldCondition(
                    key="metadata.category",
                    match=MatchValue(value="course")
                ),
                FieldCondition(
                    key="metadata.course_name",
                    match=MatchValue(value=course_name)
                )
            ]
        )

    # 3. General query
    else:

        print("Detected Category:", category)

        query_filter = Filter(
            must=[
                FieldCondition(
                    key="metadata.category",
                    match=MatchValue(value="general")
                )
            ]
        )

    print("Applied Query Filter:", query_filter)

    search_results = client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        query_filter=query_filter,
        limit=10,
        with_payload=True
    ).points

    print("Retrieved documents:", len(search_results))

    for i, point in enumerate(search_results, start=1):

        print(f"\nResult {i}")
        print("Score:", point.score)
        print("Metadata:", point.payload.get("metadata"))
        print("Text:", point.payload.get("page_content"))
        print("-" * 50)

    if category == "upcoming_batches" and not search_results:
        return "NO_UPCOMING_BATCHES"

    return search_results


if __name__ == "__main__":

    question = "Is there any upcoming  batch?"

    print("Detected Category:", detect_category(question))
    print("Detected Course:", detect_course_name(question))
    print("Detected Batches:", detect_batch_names(question))

    retrieve_documents(question)
