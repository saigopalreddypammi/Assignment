# Math Problem Solver with RAG and Human Feedback

An interactive mathematics problem-solving application that combines:
- Retrieval Augmented Generation (RAG)
- Large Language Model capabilities
- Human-in-the-loop feedback
- Real-time streaming responses

## Features

- **Interactive Chat Interface**: Clean and intuitive Streamlit-based chat UI
- **RAG Integration**: Uses mathematical knowledge base for enhanced solutions
- **Streaming Responses**: Real-time step-by-step solution display
- **Vector Store**: Persistent Qdrant vector database for efficient retrieval
- **MCP Server**: Dedicated mathematics processing capabilities

## Project Structure

```
├── fastapi_app.py        # Main FastAPI server with RAG implementation
├── streamlit_app.py      # Streamlit chat interface
├── mcp_server.py         # Math Context Protocol server
├── requirements.txt      # Project dependencies
├── 1_15775206908053.pdf # Mathematics knowledge base
└── qdrant_db/           # Vector store database
```

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set up environment variables:
Create a `.env` file with your API keys:
```
GOOGLE_API_KEY=your_google_api_key
```

3. Start the servers:

In separate terminals:
```bash
# Terminal 1: Start the MCP server
python mcp_server.py

# Terminal 2: Start the FastAPI server
python fastapi_app.py

# Terminal 3: Start the Streamlit UI
streamlit run streamlit_app.py
```

## Usage

1. Access the chat interface at http://localhost:8501
2. Enter your mathematics problem in the chat
3. Receive step-by-step solutions with:
   - Retrieved knowledge base information
   - Clear mathematical explanations
   - LaTeX-formatted equations when applicable

## Architecture

- **FastAPI Server**: Handles RAG implementation and response generation
- **Streamlit Frontend**: Provides chat interface and response display
- **MCP Server**: Processes mathematical operations
- **Qdrant Vector Store**: Stores and retrieves relevant mathematical knowledge
- **Gemini Model**: Powers the core mathematical problem-solving capabilities

## Dependencies

- FastAPI
- Streamlit
- LangChain
- Google Generative AI (Gemini)
- Qdrant
- HuggingFace Embeddings
- PyPDF Loader

## Error Handling

The application includes comprehensive error handling for:
- Server connection issues
- Invalid mathematical inputs
- Vector store operations
- Model response processing

## Future Improvements

1. Add support for more mathematical topics
2. Implement authentication system
3. Enhance RAG with multiple knowledge sources
4. Add problem categorization
5. Implement solution verification
