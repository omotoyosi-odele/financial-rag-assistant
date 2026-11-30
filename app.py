import streamlit as st
from src.rag_chain import get_rag_chain

# 1. Configure the web page settings
st.set_page_config(page_title="CIBC Financial Assistant", page_icon="🏦")
st.title("🏦 CIBC Financial Assistant")
st.markdown("Ask me anything about CIBC's 2024 and 2025 Annual Reports.")

# 2. Initialize the RAG chain in the session state
# This prevents the database and model from reloading every time you type a new message
if "chain" not in st.session_state:
    with st.spinner("Initializing local AI Engine..."):
        st.session_state.chain = get_rag_chain()

# 3. Create a list to hold the chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# 4. Display previous chat messages on the screen
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# 5. The chat input box at the bottom of the screen
if prompt := st.chat_input("E.g., What is CIBC's strategy for US Commercial banking?"):
    
    # Add the user's question to the UI and history
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Generate and display the assistant's response
    with st.chat_message("assistant"):
        with st.spinner("Analyzing reports..."):
            # This calls the LCEL chain we built in rag_chain.py
            response = st.session_state.chain.invoke(prompt)
            st.markdown(response)
            st.session_state.messages.append({"role": "assistant", "content": response})