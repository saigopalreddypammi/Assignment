import streamlit as st
import requests
import json
from typing import Iterator
import time

st.set_page_config(
    page_title="Math Problem Solver",
    page_icon="🧮",
    layout="wide"
)

# Initialize session state for chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

def format_math_content(content: str) -> str:
    """Format mathematical content for better display."""
    if '$' in content:
        return content  # Keep LaTeX formatting
    elif content.strip().startswith('**') and content.strip().endswith('**'):
        return f"### {content.strip('*')}"
    elif any(keyword in content for keyword in ['Therefore', 'Finally', 'Thus', 'orthocenter']):
        return f"🎯 **{content}**"
    return content

def stream_response(response: requests.Response) -> str:
    """Stream and accumulate the response."""
    full_response = []
    for line in response.iter_lines():
        if line:
            step = json.loads(line)["step"]
            if step.strip():
                full_response.append(format_math_content(step))
    return "\n\n".join(full_response)

def main():
    st.title("🧮 Math Problem Solver Chat")
    st.write("Chat with our math expert to solve geometry problems!")

    # Display chat messages from history
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # Chat input
    if prompt := st.chat_input("Enter your math problem..."):
        # Display user message
        with st.chat_message("user"):
            st.markdown(prompt)
        st.session_state.messages.append({"role": "user", "content": prompt})

        # Display assistant response
        with st.chat_message("assistant"):
            try:
                with st.spinner("Solving..."):
                    with requests.post(
                        "http://localhost:8001/solve",
                        json={"problem": prompt},
                        stream=True
                    ) as response:
                        solution = stream_response(response)
                        st.markdown(solution)
                        st.session_state.messages.append({"role": "assistant", "content": solution})
            except requests.exceptions.RequestException as e:
                error_msg = f"Error connecting to server: {str(e)}"
                st.error(error_msg)
                st.session_state.messages.append({"role": "assistant", "content": error_msg})
            except Exception as e:
                error_msg = f"An error occurred: {str(e)}"
                st.error(error_msg)
                st.session_state.messages.append({"role": "assistant", "content": error_msg})

if __name__ == "__main__":
    main()
