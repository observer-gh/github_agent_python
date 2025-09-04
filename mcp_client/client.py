from langgraph.prebuilt import create_react_agent
from langchain_mcp_adapters.client import MultiServerMCPClient, Connection
from langchain_openai import AzureChatOpenAI
from pydantic import SecretStr
import os
import asyncio
from dotenv import load_dotenv
load_dotenv()


# Add validation for required env vars
required_vars = ["AZURE_OPENAI_API_KEY",
                 "AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_CHAT_DEPLOYMENT", "GITHUB_TOKEN"]
missing_vars = [var for var in required_vars if not os.getenv(var)]
if missing_vars:
    raise ValueError(f"Missing required environment variables: {missing_vars}")
# ----- LLM (Azure OpenAI) -----
llm = AzureChatOpenAI(
    api_key=SecretStr(os.getenv("AZURE_OPENAI_API_KEY", "")),
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
    api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
    model=os.getenv("AZURE_OPENAI_CHAT_DEPLOYMENT"),  # e.g., gpt-4o
    temperature=0,
)

SERVER_CONFIG = {
    "my-github-mcp": {
        "transport": "stdio",
        "command": os.path.abspath("/Users/observer/github/클테코/github_agent_python/mcp_server/.venv/bin/python"),
        "args": [os.path.abspath("/Users/observer/github/클테코/github_agent_python/mcp_server/main.py")],
        # optional
        "env": {"GITHUB_TOKEN": os.getenv("GITHUB_TOKEN", "")}
    }
}


async def main():
    client = MultiServerMCPClient(SERVER_CONFIG)  # type: ignore
    try:
        # Discover tools from all configured servers
        tools = await client.get_tools()  # <-- no context manager
        if not tools:
            print("Warning: No tools discovered")
        agent = create_react_agent(llm, tools)

        print("\n== list_repos ==")
        res = await agent.ainvoke({"messages": "List 5 repos of 'octocat' using the available tool."})
        print(res["messages"][-1].content)

        print("\n== list_issues ==")
        res = await agent.ainvoke({"messages": "Show open issues for octocat/Hello-World using the tool."})
        print(res["messages"][-1].content)

        print("\n== optional issue create test ==")
        # Optional write test:
        res = await agent.ainvoke({"messages": "Create an issue 'MCP client test' in <owner>/<repo> with body 'via MCP'."})
        print(res["messages"][-1].content)

    finally:
        # MultiServerMCPClient doesn't have aclose method
        pass  # Client cleanup is handled automatically

if __name__ == "__main__":
    asyncio.run(main())
