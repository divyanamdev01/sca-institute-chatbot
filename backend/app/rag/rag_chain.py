
from app.rag.retriever import retrieve_documents
from app.rag.llm import generate_answer



def get_context(question):

    retrieved_docs = retrieve_documents(question)

    if retrieved_docs == "NO_UPCOMING_BATCHES":
        return "Currently, there are no upcoming batches scheduled at SCA. Please check the institute website for future batch announcements."

    if isinstance(retrieved_docs, str):
        return retrieved_docs

    context = ""

    for doc in retrieved_docs:
        text = doc.payload.get("page_content", "")

        if text:
            context += text + "\n\n"

    return context



def ask_question(question):

    context = get_context(question)

    if not context.strip():
        return "Sorry, I don't have information about this in my available data."

    answer = generate_answer(question, context)

    return answer
