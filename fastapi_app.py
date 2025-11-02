from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
import asyncio
import json
from typing import AsyncGenerator
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langgraph.graph import StateGraph, END, MessagesState
from langgraph.prebuilt import ToolNode
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface.embeddings import HuggingFaceEmbeddings
from langchain_classic.tools.retriever import create_retriever_tool
from langchain_qdrant import QdrantVectorStore, RetrievalMode
from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, VectorParams
from langchain_mcp_adapters.client import MultiServerMCPClient

# Load environment variables
load_dotenv()

# Initialize FastAPI
app = FastAPI()

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize MCP client
mcp_client = MultiServerMCPClient({
    "math": {
        "transport": "streamable_http",
        "url": "http://localhost:8000/mcp",
    }
})

# Load and process PDF
file_path = "./1_15775206908053.pdf"
loader = PyPDFLoader(file_path)
docs = loader.load()
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200,
)
docs_split = text_splitter.split_documents(docs)

# Initialize embeddings
embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-mpnet-base-v2")

# Initialize Qdrant client
qdrant_client = QdrantClient(path="./qdrant_db")

# Set up vector store
collection_name = "math_collection"
collections = qdrant_client.get_collections().collections
existing_collections = [col.name for col in collections]

try:
    if collection_name not in existing_collections:
        # Create new collection
        qdrant_client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=768, distance=Distance.COSINE),
        )
        print(f"Created new collection: {collection_name}")

        # Initialize vector store and add documents
        vector_store = QdrantVectorStore(
            client=qdrant_client,
            collection_name=collection_name,
            embedding=embeddings,
            retrieval_mode=RetrievalMode.DENSE
        )
        vector_store.add_documents(docs_split)
    else:
        print(f"Using existing collection: {collection_name}")
        vector_store = QdrantVectorStore(
            client=qdrant_client,
            collection_name=collection_name,
            embedding=embeddings,
            retrieval_mode=RetrievalMode.DENSE
        )
except Exception as e:
    print(f"Error with Qdrant setup: {str(e)}")
    raise

# Create retriever and tool
retriever = vector_store.as_retriever()
retriever_tool = create_retriever_tool(
    retriever,
    "retrieve_math_information",
    "Search and return information about Mathematics from the knowledge base."
)

# Initialize LangChain components
llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash")

# Get MCP tools
tools = asyncio.run(mcp_client.get_tools())
print("Loaded tools from MCP servers:", tools)

# Create workflow graph
workflow = StateGraph(MessagesState)

# Initial processing node
async def initial_processing(state):
    """Generate initial response to the user's question."""
    messages = state["messages"]
    initial_response = await llm.ainvoke(messages)
    return {"messages": messages + [initial_response]}

# Tool processing node
async def tool_processing(state):
    """Process tool calls and generate responses."""
    messages = state["messages"]
    last_message = messages[-1]
    
    # Use retriever to get relevant context
    retrieval_result = await retriever.ainvoke(last_message.content)
    if retrieval_result:
        context_message = SystemMessage(content=f"Relevant information from knowledge base: {retrieval_result}")
        messages.append(context_message)
    
    tool_response = await llm.ainvoke(messages)
    return {"messages": messages + [tool_response]}

# Review node for final processing
async def review_node(state):
    """Final review and improvement of the response."""
    messages = state["messages"]
    review_response = await llm.ainvoke(messages)
    return {"messages": messages + [review_response]}

# Add nodes and configure workflow
workflow.add_node("initial", initial_processing)
workflow.add_node("tools", ToolNode([retriever_tool] + tools))
workflow.add_node("process", tool_processing)
workflow.add_node("review", review_node)

# Configure edges
workflow.set_entry_point("initial")
workflow.add_edge("initial", "tools")
workflow.add_edge("tools", "process")
workflow.add_edge("process", "review")
workflow.add_edge("review", END)

# Compile graph
graph = workflow.compile()

async def generate_math_steps(problem: str) -> AsyncGenerator[str, None]:
    """Generate math solution steps using LangChain agent with RAG."""
    try:
        # Initial step
        yield json.dumps({"step": "Searching knowledge base for relevant information..."}) + "\n"
        
        # Prepare input with system context
        input_data = {
            "messages": [
                SystemMessage(content="""You are an expert mathematics professor helping students solve geometry problems.
                    Please provide clear, step-by-step solutions. Format your response with proper spacing and mathematical notation.
                    If you find relevant information in the knowledge base, incorporate it into your explanation."""),
                HumanMessage(content=problem)
            ]
        }
        
        # Get solution from the workflow
        response = await graph.ainvoke(input_data)
        
        # Process and stream the response
        if "messages" in response:
            solution_sent = False
            for msg in response["messages"]:
                if isinstance(msg, SystemMessage) and "Relevant information" in msg.content:
                    yield json.dumps({"step": "Found relevant information in the knowledge base."}) + "\n"
                elif isinstance(msg, AIMessage) and not solution_sent:
                    # Format and send the solution
                    solution = msg.content
                    if solution.strip():
                        yield json.dumps({"step": solution}) + "\n"
                        solution_sent = True
        
        if not solution_sent:
            yield json.dumps({"step": "I processed your question but couldn't generate a complete solution. Please try rephrasing your question."}) + "\n"
    
    except Exception as e:
        yield json.dumps({"step": f"I apologize, but I encountered an error: {str(e)}"}) + "\n"

@app.post("/solve")
async def solve_math_problem(request: Request):
    """Endpoint to solve math problems with streaming response."""
    data = await request.json()
    problem = data.get("problem", "")
    
    return StreamingResponse(
        generate_math_steps(problem),
        media_type='text/event-stream'
    )

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
