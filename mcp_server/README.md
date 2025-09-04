# my GitHub MCP Server

A Model Context Protocol (MCP) server that provides GitHub integration using fastmcp and PyGithub.

## Features

- **list_repos**: List repositories for a GitHub user or organization
- **list_issues**: List issues for a GitHub repository with state filtering
- **create_issue**: Create new issues in GitHub repositories

## Setup

1. **Install dependencies**:

   ```bash
   uv add fastmcp PyGithub python-dotenv
   ```

2. **Set up GitHub token**:
   - Create a GitHub Personal Access Token at https://github.com/settings/tokens
   - Required scopes: `repo` (for private repos), `public_repo` (for public repos)
   - Copy `env.example` to `.env` and add your token:
     ```bash
     cp env.example .env
     # Edit .env and add your GitHub token
     ```

## Usage

Run the server:

```bash
python main.py
```

The server will start and be ready to accept MCP connections.

## Tools

### list_repos(username)

Lists all repositories for a GitHub user or organization.

**Parameters:**

- `username` (str): GitHub username or organization name

**Returns:** List of repository information including name, description, URL, stars, language, etc.

### list_issues(owner, repo, state="open")

Lists issues for a GitHub repository.

**Parameters:**

- `owner` (str): Repository owner (username or organization)
- `repo` (str): Repository name
- `state` (str, optional): Issue state filter ("open", "closed", "all"). Defaults to "open"

**Returns:** List of issue information including number, title, state, URL, labels, etc.

### create_issue(owner, repo, title, body="")

Creates a new issue in a GitHub repository.

**Parameters:**

- `owner` (str): Repository owner (username or organization)
- `repo` (str): Repository name
- `title` (str): Issue title
- `body` (str, optional): Issue body/description

**Returns:** Created issue information including number, URL, and success message.

## Error Handling

All tools return structured JSON responses with clear error messages when operations fail. Common error scenarios include:

- Invalid GitHub token
- Repository not found or inaccessible
- Insufficient permissions
- Invalid parameters

## Requirements

- Python 3.8+
- GitHub Personal Access Token
- fastmcp
- PyGithub
- python-dotenv
