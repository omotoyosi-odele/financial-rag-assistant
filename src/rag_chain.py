import os
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.chat_models import ChatOllama
# from langchain_core.retrievers import ContextualCompressionRetriever
# from langchain_community.document_compressors.flashrank import FlashrankRerank
# from langchain_core.prompts import PromptTemplate
# from langchain_core.runnables import RunnablePassthrough
# from langchain_core.output_parsers import StrOutputParser

# 1. Standard Logic Flows (The Retriever itself)
from langchain.retrievers import ContextualCompressionRetriever

# 2. Third-Party Integrations (The FlashRank Reranker)
from langchain_community.document_compressors.flashrank import FlashrankRerank

# 3. The Blueprints (Base classes and LCEL tools)
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser

os.environ["CHROMA_USER_AGENT"] = "langchain"
CHROMA_DIR = "data/chroma_db"

def format_docs(docs):
    return "\n\n".join(doc.page_content for doc in docs)

def get_rag_components():
    # 1. Standard Setup
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    vector_store = Chroma(persist_directory=CHROMA_DIR, embedding_function=embeddings)
    
    # 2. The "Wide Net" Retriever (Get more candidates)
    base_retriever = vector_store.as_retriever(search_kwargs={"k": 20})
    
    # 3. The Advanced Reranker (FlashRank)
    # This will re-score the 20 chunks and return only the best 5
    compressor = FlashrankRerank(model="ms-marco-MiniLM-L-12-v2", top_n=5)
    
    # 4. Create the Compression Retriever
    compression_retriever = ContextualCompressionRetriever(
        base_compressor=compressor, 
        base_retriever=base_retriever
    )
    
    # 5. The Rest remains similar
    llm = ChatOllama(model="llama3.2", temperature=0)
    
    template = """You are a strategic AI Assistant analyzing CIBC financial reports.
    Use the following highly-ranked context to answer the question accurately.
    Context: {context}
    Question: {question}
    Answer:"""
    
    prompt = PromptTemplate.from_template(template)
    
    # The chain now uses the 'compression_retriever'
    answer_chain = prompt | llm | StrOutputParser()
    return compression_retriever, answer_chain


def get_rag_chain():
    retriever, answer_chain = get_rag_components()
    return ({"context": retriever | format_docs, "question": RunnablePassthrough()} | answer_chain)

if __name__ == "__main__":
    chain = get_rag_chain()
    # Test with a complex query to see the Reranker in action
    response = chain.invoke("Explain the leadership transition details for the CEO role in 2025.")
    print(response)