import streamlit as st
from time import perf_counter

from langchain_core.messages import HumanMessage
from langgraph.errors import GraphRecursionError

from src.agent import build_agent
from src.agent_policy import CLARIFICATION_ANSWER, ABSTENTION
from src.verification import check_citations


st.set_page_config(
    page_title="Financial Research Assistant",
    layout="wide"
)

st.title("Financial Research Assistant")

st.caption(
    "Local agentic research over CIBC's 2024 and 2025 annual reports. "
    "Each question is processed independently."
)


@st.cache_resource
def load_agent():
    return build_agent(repair_enabled=True)


with st.spinner("Loading the research assistant..."):
    agent = load_agent()


with st.sidebar:
    st.header("Research sources")
    st.write("CIBC 2024 Annual Report")
    st.write("CIBC 2025 Annual Report")

    st.header("Language model")
    st.write("Qwen3 8B via Ollama")

    st.header("Example questions")
    st.write("Compare reported net income in 2024 and 2025.")
    st.write("How did total revenue change between 2024 and 2025?")
    st.write("Why were certain 2023 financial figures restated?")


if "messages" not in st.session_state:
    st.session_state.messages = []


def display_message(message):
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

        if message["role"] == "assistant":
            with st.expander("Research trace"):
                st.caption(
                    f"Execution time: {message['latency']:.2f} seconds"
                )

                if message["content"] == CLARIFICATION_ANSWER:
                    st.write("Status: clarification requested")
                elif message["content"] == ABSTENTION:
                    st.write("Status: insufficient verified evidence")
                else:
                    st.write("Valid source references:", message["citation_check"])

                for call in message["tool_calls"]:
                    st.write(call["name"])
                    st.json(call["args"])


for message in st.session_state.messages:
    display_message(message)


question = st.chat_input("Ask a financial research question...")

if question:

    user_message = {
        "role": "user",
        "content": question
    }

    st.session_state.messages.append(user_message)
    display_message(user_message)

    start = perf_counter()

    with st.spinner("Researching annual reports..."):
        try:
            result = agent.invoke(
                {"messages": [HumanMessage(content=question)]},
                config={"recursion_limit": 12}
            )

            messages = result["messages"]
            answer = messages[-1].content

            tool_calls = [
                call
                for message in messages
                for call in getattr(message, "tool_calls", [])
            ]

            citation_valid = check_citations(
                answer, messages
            )

        except GraphRecursionError:
            answer = "Research stopped: maximum graph steps reached."
            tool_calls = []
            citation_valid = False

    assistant_message = {
        "role": "assistant",
        "content": answer,
        "tool_calls": tool_calls,
        "citation_check": citation_valid,
        "latency": perf_counter() - start
    }

    st.session_state.messages.append(assistant_message)
    display_message(assistant_message)
