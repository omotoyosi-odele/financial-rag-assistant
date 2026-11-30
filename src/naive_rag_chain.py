from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.chat_models import ChatOllama
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser

# Define the path to our database
CHROMA_DIR = "data/chroma_db"

def format_docs(docs):
    """Helper function to combine the retrieved documents into a single string."""
    return "\n\n".join(doc.page_content for doc in docs)

def get_rag_components():
    """Builds and returns the LCEL retrieval chain."""
    
    # 1. Initialize the same embedding model we used for ingestion
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    
    # 2. Load the local vector database
    vector_store = Chroma(
        persist_directory=CHROMA_DIR,
        embedding_function=embeddings
    )
    
    # 3. Create a retriever to fetch the top 5 most relevant chunks
    retriever = vector_store.as_retriever(search_kwargs={"k": 15})
    
    # 4. Initialize the local Llama 3.2 model via Ollama
    # Temperature 0 keeps the model factual and prevents hallucination
    llm = ChatOllama(model="llama3.2", temperature=0)
    
    # 5. Define the prompt template instructing the model how to behave
    template = """You are a strategic AI Assistant analyzing CIBC financial reports.
    Use the following pieces of retrieved context to answer the question accurately.
    If you don't know the answer based on the context, just say that you don't know.
    Keep the answer concise and professional.

    Context: {context}
    
    Question: {question}
    
    Answer:"""
    
    prompt = PromptTemplate.from_template(template)
    
    # 6. Build the LCEL Chain
    answer_chain = prompt | llm | StrOutputParser()
    return retriever, answer_chain


def get_rag_chain():
    retriever, answer_chain = get_rag_components()
    return ({"context": retriever | format_docs, "question": RunnablePassthrough()} | answer_chain)

# A quick test block to run it directly in the terminal
if __name__ == "__main__":
    print("Initializing RAG Chain...")
    chain = get_rag_chain()
    
    # test_question = "What were CIBC's primary strategic priorities or growth drivers mentioned in the reports?"
    test_question = "Who is the President and Chief Executive Officer of CIBC?"
    print(f"\nAsking: {test_question}\n")
    print("Thinking... (Llama 3.2 is reading the documents)\n")
    
    # Invoke the chain with the test question
    response = chain.invoke(test_question)
    
    print("Response:")
    print("-" * 40)
    print(response)
    print("-" * 40)