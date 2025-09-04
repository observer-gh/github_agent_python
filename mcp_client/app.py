from contextlib import asynccontextmanager
from typing import Optional
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.prebuilt import create_react_agent
from langchain_openai import AzureChatOpenAI
import os
import asyncio

from dotenv import load_dotenv
from fastapi import FastAPI
from pydantic import BaseModel, SecretStr

load_dotenv()


# ==== 0) 설정 ====
ALLOW_WRITE = os.getenv("ALLOW_WRITE", "0") == "1"


SERVER_CONFIG = {
    "github-mcp": {
        "transport": "stdio",
        "command": os.path.abspath("/Users/observer/github/클테코/github_agent_python/mcp_server/.venv/bin/python"),
        "args": [os.path.abspath("/Users/observer/github/클테코/github_agent_python/mcp_server/main.py")],
        # 서버에 직접 환경변수 주입하고 싶으면 아래 주석 해제
        "env": {"GITHUB_TOKEN": os.getenv("GITHUB_TOKEN", "")}
    }
}

# Add validation like in client.py
required_vars = ["AZURE_OPENAI_API_KEY",
                 "AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_CHAT_DEPLOYMENT"]
missing_vars = [var for var in required_vars if not os.getenv(var)]
if missing_vars:
    raise ValueError(f"Missing required environment variables: {missing_vars}")

# ==== 1) LLM ====
llm = AzureChatOpenAI(
    api_key=SecretStr(os.getenv("AZURE_OPENAI_API_KEY", "")),
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
    api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
    # This should be the deployment name
    model=os.getenv("AZURE_OPENAI_CHAT_DEPLOYMENT"),
    temperature=0,
)

# ==== 2) 전역 클라이언트/에이전트 ====
client: Optional[MultiServerMCPClient] = None
agent = None


async def build_agent():
    global client, agent

    # Clean up any existing MCP server processes before starting
    import subprocess
    try:
        subprocess.run(["pkill", "-f", "mcp_server/main.py"],
                       capture_output=True, timeout=5.0)
        print("🧹 Cleaned up existing MCP server processes")
    except:
        pass

    print("🔄 Initializing MCP client...")
    client = MultiServerMCPClient(SERVER_CONFIG)  # type: ignore

    print("🔄 Discovering tools from MCP server...")
    try:
        tools = await asyncio.wait_for(client.get_tools(), timeout=30.0)
        print(f"✅ Found {len(tools)} tools")
    except asyncio.TimeoutError:
        print("❌ Timeout: MCP server connection took too long")
        raise Exception("MCP server connection timeout")

    # 읽기만 허용: create_issue 같은 쓰기 툴 제거 (ALLOW_WRITE=1일 때만 포함)
    if not ALLOW_WRITE:
        original_count = len(tools)
        write_tools = [t.name for t in tools if "create" in t.name.lower(
        ) or "update" in t.name.lower() or "delete" in t.name.lower()]
        tools = [t for t in tools if not ("create" in t.name.lower(
        ) or "update" in t.name.lower() or "delete" in t.name.lower())]
        print(
            f"🔒 Filtered out write tools: {original_count} → {len(tools)} tools")
        print(f"🔒 Removed tools: {write_tools}")

        print("🔄 Creating React agent...")

    # Test the LLM first
    try:
        print("🧪 Testing LLM...")
        test_response = await llm.ainvoke("Say 'Hello, world!'")
        print(f"✅ LLM test successful: {test_response.content[:50]}...")
    except Exception as e:
        print(f"❌ LLM test failed: {e}")
        raise

    agent = create_react_agent(
        llm,
        tools,
    )
    print("✅ Agent ready!")

    # Debug: Print available tool names
    print("🔧 Available tools:")
    for tool in tools:
        print(f"  - {tool.name}")


async def shutdown_agent():
    global client
    if client:
        # Clean up MCP server subprocesses manually
        import subprocess
        try:
            # Kill any remaining MCP server processes
            subprocess.run(["pkill", "-f", "mcp_server/main.py"],
                           capture_output=True, timeout=5.0)
        except:
            pass
        client = None

# ==== 3) FastAPI ====


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await build_agent()
    yield
    # Shutdown
    await shutdown_agent()

app = FastAPI(lifespan=lifespan)


class ChatIn(BaseModel):
    message: str


class ChatOut(BaseModel):
    reply: str


@app.post("/chat", response_model=ChatOut)
async def chat(body: ChatIn):
    if agent is None:
        return ChatOut(reply="Agent not initialized")

    # Add context about write permissions
    message = body.message
    if not ALLOW_WRITE and any(word in message.lower() for word in ["create", "write", "add", "new issue"]):
        message = f"{message}\n\nNote: Write operations (like creating issues) are currently disabled. You can only read data."

    try:
        # 단일 턴 호출 with timeout
        print(f"🔄 Processing: {message[:50]}...")
        print("🔄 Calling agent.ainvoke...")

        # Create a task with timeout
        task = asyncio.create_task(agent.ainvoke({"messages": message}))
        res = await asyncio.wait_for(task, timeout=30.0)

        print("🔄 Extracting response...")
        text = res["messages"][-1].content if res.get("messages") else ""
        # 문자열 아닌 구조가 올 수도 있어서 안전 처리
        if isinstance(text, list):
            text = "\n".join(str(x) for x in text)
        print("✅ Response generated")
        return ChatOut(reply=str(text))
    except asyncio.TimeoutError:
        print("❌ Agent response timeout after 30 seconds")
        return ChatOut(reply="Sorry, the request took too long to process. Please try again.")
    except Exception as e:
        print(f"❌ Agent error: {e}")
        return ChatOut(reply=f"An error occurred: {str(e)}")
