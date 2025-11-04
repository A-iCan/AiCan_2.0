import streamlit as st
from langchain.chains import ConversationChain
from langchain_community.chat_message_histories import StreamlitChatMessageHistory
from langchain.memory import ConversationBufferMemory
from langchain_core.prompts import PromptTemplate
from langchain_community.llms import Ollama


def create_chatbot():
    """
    Creates a chatbot application with memory using Streamlit and LangChain.
    """
    st.header("🤖 Chatbot with Memory")

    # Set up memory
    msgs = StreamlitChatMessageHistory(key="langchain_messages")
    memory = ConversationBufferMemory(memory_key="history", chat_memory=msgs)

    # Set up the LLM
    try:
        llm = Ollama(model="llama2")
    except Exception as e:
        st.error(f"Failed to initialize the language model: {e}")
        st.info(
            "Please ensure the Ollama service is running and the 'llama2' model is available."
        )
        return

    # Set up the conversation chain
    prompt_template = """
    You are a helpful assistant.
    {history}
    Human: {input}
    Assistant:
    """
    prompt = PromptTemplate(
        input_variables=["history", "input"], template=prompt_template
    )

    conversation = ConversationChain(
        llm=llm,
        prompt=prompt,
        memory=memory,
        verbose=False,
    )

    # Render the chat history
    for msg in msgs.messages:
        st.chat_message(msg.type).write(msg.content)

    # Handle new user input
    if prompt := st.chat_input("What is up?"):
        st.chat_message("human").write(prompt)
        response = conversation.run(prompt)
        st.chat_message("ai").write(response)

        # Rerun to show the latest messages
        st.experimental_rerun()
