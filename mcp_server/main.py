#!/usr/bin/env python3
"""
GitHub MCP Server using fastmcp and PyGithub
Provides tools for listing repositories, issues, and creating issues.
"""

import os
import json
import signal
import sys
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from dotenv import load_dotenv
from fastmcp import FastMCP
from github import Github, Auth

# Load environment variables
load_dotenv()

# Initialize FastMCP server
mcp = FastMCP("github-mcp")

# Get GitHub token from environment
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
if not GITHUB_TOKEN:
    raise ValueError("GITHUB_TOKEN environment variable is required")

# Initialize GitHub client
github_client = Github(auth=Auth.Token(GITHUB_TOKEN))


@dataclass
class Repository:
    """Repository information"""
    name: str
    full_name: str
    description: Optional[str]
    private: bool
    html_url: str
    stargazers_count: int
    language: Optional[str]


@dataclass
class Issue:
    """Issue information"""
    number: int
    title: str
    state: str
    html_url: str
    created_at: str
    updated_at: str
    user: str
    labels: List[str]


@mcp.tool
def list_repos(username: str) -> List[Dict[str, Any]]:
    """
    List repositories for a GitHub user or organization.

    Args:
        username: GitHub username or organization name

    Returns:
        List of repository information with structured JSON output
    """
    try:
        # Get user/organization
        user = github_client.get_user(username)
        repos = user.get_repos()

        # Convert to structured format
        repo_list = []
        for repo in repos:
            repo_info = Repository(
                name=repo.name,
                full_name=repo.full_name,
                description=repo.description,
                private=repo.private,
                html_url=repo.html_url,
                stargazers_count=repo.stargazers_count,
                language=repo.language
            )
            repo_list.append({
                "name": repo_info.name,
                "full_name": repo_info.full_name,
                "description": repo_info.description,
                "private": repo_info.private,
                "html_url": repo_info.html_url,
                "stargazers_count": repo_info.stargazers_count,
                "language": repo_info.language
            })

        return repo_list

    except Exception as e:
        return [{
            "error": f"Failed to list repositories for {username}: {str(e)}",
            "details": "Check if the username exists and is accessible"
        }]


@mcp.tool
def list_issues(owner: str, repo: str, state: str = "open") -> List[Dict[str, Any]]:
    """
    List issues for a GitHub repository.

    Args:
        owner: Repository owner (username or organization)
        repo: Repository name
        state: Issue state filter ("open", "closed", "all")

    Returns:
        List of issue information with structured JSON output
    """
    try:
        # Validate state parameter
        if state not in ["open", "closed", "all"]:
            return [{
                "error": f"Invalid state '{state}'. Must be 'open', 'closed', or 'all'"
            }]

        # Get repository
        repository = github_client.get_repo(f"{owner}/{repo}")
        issues = repository.get_issues(state=state)

        # Convert to structured format
        issue_list = []
        for issue in issues:
            # Skip pull requests (they're also issues)
            if issue.pull_request:
                continue

            issue_info = Issue(
                number=issue.number,
                title=issue.title,
                state=issue.state,
                html_url=issue.html_url,
                created_at=issue.created_at.isoformat(),
                updated_at=issue.updated_at.isoformat(),
                user=issue.user.login,
                labels=[label.name for label in issue.labels]
            )
            issue_list.append({
                "number": issue_info.number,
                "title": issue_info.title,
                "state": issue_info.state,
                "html_url": issue_info.html_url,
                "created_at": issue_info.created_at,
                "updated_at": issue_info.updated_at,
                "user": issue_info.user,
                "labels": issue_info.labels
            })

        return issue_list

    except Exception as e:
        return [{
            "error": f"Failed to list issues for {owner}/{repo}: {str(e)}",
            "details": "Check if the repository exists and is accessible"
        }]


@mcp.tool
def create_issue(owner: str, repo: str, title: str, body: str = "") -> Dict[str, Any]:
    """
    Create a new issue in a GitHub repository.

    Args:
        owner: Repository owner (username or organization)
        repo: Repository name
        title: Issue title
        body: Issue body/description (optional)

    Returns:
        Created issue information with structured JSON output
    """
    try:
        # Validate inputs
        if not title.strip():
            return {
                "error": "Issue title cannot be empty"
            }

        # Get repository
        repository = github_client.get_repo(f"{owner}/{repo}")

        # Create issue
        issue = repository.create_issue(
            title=title,
            body=body
        )

        # Return structured response
        return {
            "number": issue.number,
            "title": issue.title,
            "state": issue.state,
            "html_url": issue.html_url,
            "created_at": issue.created_at.isoformat(),
            "user": issue.user.login,
            "body": issue.body,
            "message": f"Successfully created issue #{issue.number} in {owner}/{repo}"
        }

    except Exception as e:
        return {
            "error": f"Failed to create issue in {owner}/{repo}: {str(e)}",
            "details": "Check if you have write access to the repository"
        }


@mcp.tool
def list_pull_requests(owner: str, repo: str, state: str = "open") -> List[Dict[str, Any]]:
    """
    List pull requests for a GitHub repository.

    Args:
        owner: Repository owner (username or organization)
        repo: Repository name
        state: PR state filter ("open", "closed", "all")

    Returns:
        List of PR info with structured JSON output

    """
    try:
        if state not in ["open", "closed", "all"]:
            return [{"error": f"Invalid state '{state}'. Must be 'open', 'closed', or 'all'"}]

        repository = github_client.get_repo(f"{owner}/{repo}")
        pulls = repository.get_pulls(
            state=state, sort="created", direction="desc")

        pr_list = []
        for pr in pulls:
            pr_list.append({
                "number": pr.number,
                "title": pr.title,
                "state": pr.state,                 # "open"/"closed"
                "draft": getattr(pr, "draft", False),
                "html_url": pr.html_url,
                "created_at": pr.created_at.isoformat() if pr.created_at else None,
                "updated_at": pr.updated_at.isoformat() if pr.updated_at else None,
                "user": pr.user.login if pr.user else None,
                "base": pr.base.ref if pr.base else None,
                "head": pr.head.ref if pr.head else None
            })
        return pr_list

    except Exception as e:
        return [{
            "error": f"Failed to list pull requests for {owner}/{repo}: {str(e)}",
            "details": "Check if the repository exists and is accessible"
        }]


@mcp.tool
def create_pull_request(owner: str, repo: str, title: str, head: str, base: str = "main", body: str = "") -> Dict[str, Any]:
    """
    Create a new pull request in a GitHub repository.

    Args:
        owner: Repository owner (username or organization)
        repo: Repository name
        title: Pull request title
        head: Source branch (the branch with changes)
        base: Target branch (the branch to merge into, default: "main")
        body: Pull request description (optional)

    Returns:
        Created pull request information with structured JSON output
    """
    try:
        # Validate inputs
        if not title.strip():
            return {
                "error": "Pull request title cannot be empty"
            }

        if not head.strip():
            return {
                "error": "Head branch cannot be empty"
            }

        # Get repository
        repository = github_client.get_repo(f"{owner}/{repo}")

        # Create pull request
        pr = repository.create_pull(
            title=title,
            body=body,
            head=head,
            base=base
        )

        # Return structured response
        return {
            "number": pr.number,
            "title": pr.title,
            "state": pr.state,
            "draft": getattr(pr, "draft", False),
            "html_url": pr.html_url,
            "created_at": pr.created_at.isoformat(),
            "user": pr.user.login if pr.user else None,
            "base": pr.base.ref if pr.base else None,
            "head": pr.head.ref if pr.head else None,
            "body": pr.body,
            "message": f"Successfully created pull request #{pr.number} in {owner}/{repo}"
        }

    except Exception as e:
        return {
            "error": f"Failed to create pull request in {owner}/{repo}: {str(e)}",
            "details": "Check if you have write access and the branches exist"
        }


@mcp.tool
def merge_pull_request(owner: str, repo: str, pr_number: int, merge_method: str = "merge") -> Dict[str, Any]:
    """
    Merge a pull request.

    Args:
        owner: Repository owner (username or organization)
        repo: Repository name
        pr_number: Pull request number
        merge_method: Merge method ("merge", "squash", "rebase")

    Returns:
        Merge result with structured JSON output
    """
    try:
        if merge_method not in ["merge", "squash", "rebase"]:
            return {
                "error": f"Invalid merge method '{merge_method}'. Must be 'merge', 'squash', or 'rebase'"
            }

        repository = github_client.get_repo(f"{owner}/{repo}")
        pr = repository.get_pull(pr_number)

        if pr.state != "open":
            return {
                "error": f"Pull request #{pr_number} is not open (current state: {pr.state})"
            }

        # Merge the pull request
        merge_result = pr.merge(merge_method=merge_method)

        return {
            "number": pr.number,
            "title": pr.title,
            "merged": merge_result.merged,
            "merge_message": merge_result.message,
            "sha": merge_result.sha,
            "html_url": pr.html_url,
            "merge_method": merge_method,
            "message": f"Successfully merged pull request #{pr_number} in {owner}/{repo}"
        }

    except Exception as e:
        return {
            "error": f"Failed to merge pull request #{pr_number} in {owner}/{repo}: {str(e)}",
            "details": "Check if you have merge permissions and the PR is mergeable"
        }


@mcp.tool
def close_pull_request(owner: str, repo: str, pr_number: int) -> Dict[str, Any]:
    """
    Close a pull request without merging.

    Args:
        owner: Repository owner (username or organization)
        repo: Repository name
        pr_number: Pull request number

    Returns:
        Close result with structured JSON output
    """
    try:
        repository = github_client.get_repo(f"{owner}/{repo}")
        pr = repository.get_pull(pr_number)

        if pr.state != "open":
            return {
                "error": f"Pull request #{pr_number} is already {pr.state}"
            }

        # Close the pull request
        pr.edit(state="closed")

        return {
            "number": pr.number,
            "title": pr.title,
            "state": "closed",
            "html_url": pr.html_url,
            "message": f"Successfully closed pull request #{pr_number} in {owner}/{repo}"
        }

    except Exception as e:
        return {
            "error": f"Failed to close pull request #{pr_number} in {owner}/{repo}: {str(e)}",
            "details": "Check if you have write permissions"
        }


@mcp.tool
def update_pull_request(owner: str, repo: str, pr_number: int, title: str | None = None, body: str | None = None) -> Dict[str, Any]:
    """
    Update a pull request's title and/or body.

    Args:
        owner: Repository owner (username or organization)
        repo: Repository name
        pr_number: Pull request number
        title: New title (optional)
        body: New body (optional)

    Returns:
        Update result with structured JSON output
    """
    try:
        repository = github_client.get_repo(f"{owner}/{repo}")
        pr = repository.get_pull(pr_number)

        # Prepare update data
        update_data = {}
        if title is not None:
            update_data["title"] = title
        if body is not None:
            update_data["body"] = body

        if not update_data:
            return {
                "error": "No updates provided. Please specify title and/or body."
            }

        # Update the pull request
        pr.edit(**update_data)

        return {
            "number": pr.number,
            "title": pr.title,
            "body": pr.body,
            "state": pr.state,
            "html_url": pr.html_url,
            "updated_fields": list(update_data.keys()),
            "message": f"Successfully updated pull request #{pr_number} in {owner}/{repo}"
        }

    except Exception as e:
        return {
            "error": f"Failed to update pull request #{pr_number} in {owner}/{repo}: {str(e)}",
            "details": "Check if you have write permissions"
        }


@mcp.tool
def list_pull_request_comments(owner: str, repo: str, pr_number: int) -> List[Dict[str, Any]]:
    """
    List comments for a pull request.

    Args:
        owner: Repository owner (username or organization)
        repo: Repository name
        pr_number: Pull request number

    Returns:
        List of comments with structured JSON output
    """
    try:
        repository = github_client.get_repo(f"{owner}/{repo}")
        pr = repository.get_pull(pr_number)

        comments = pr.get_issue_comments()

        comment_list = []
        for comment in comments:
            comment_list.append({
                "id": comment.id,
                "user": comment.user.login if comment.user else None,
                "body": comment.body,
                "created_at": comment.created_at.isoformat(),
                "updated_at": comment.updated_at.isoformat() if comment.updated_at else None,
                "html_url": comment.html_url
            })

        return comment_list

    except Exception as e:
        return [{
            "error": f"Failed to list comments for pull request #{pr_number} in {owner}/{repo}: {str(e)}",
            "details": "Check if the pull request exists and is accessible"
        }]


@mcp.tool
def add_pull_request_comment(owner: str, repo: str, pr_number: int, body: str) -> Dict[str, Any]:
    """
    Add a comment to a pull request.

    Args:
        owner: Repository owner (username or organization)
        repo: Repository name
        pr_number: Pull request number
        body: Comment body

    Returns:
        Created comment with structured JSON output
    """
    try:
        if not body.strip():
            return {
                "error": "Comment body cannot be empty"
            }

        repository = github_client.get_repo(f"{owner}/{repo}")
        pr = repository.get_pull(pr_number)

        # Add comment
        comment = pr.create_issue_comment(body)

        return {
            "id": comment.id,
            "user": comment.user.login if comment.user else None,
            "body": comment.body,
            "created_at": comment.created_at.isoformat(),
            "html_url": comment.html_url,
            "message": f"Successfully added comment to pull request #{pr_number} in {owner}/{repo}"
        }

    except Exception as e:
        return {
            "error": f"Failed to add comment to pull request #{pr_number} in {owner}/{repo}: {str(e)}",
            "details": "Check if you have write permissions"
        }


@mcp.tool
def list_branches(owner: str, repo: str) -> List[Dict[str, Any]]:
    """
    List branches for a GitHub repository.

    Args:
        owner: Repository owner (username or organization)
        repo: Repository name

    Returns:
        List of branch info with structured JSON output
    """
    try:
        repository = github_client.get_repo(f"{owner}/{repo}")
        branches = repository.get_branches()

        branch_list = []
        for branch in branches:
            branch_list.append({
                "name": branch.name,
                "commit_sha": branch.commit.sha,
                "commit_message": branch.commit.commit.message,
                "commit_author": branch.commit.commit.author.name if branch.commit.commit.author else None,
                "commit_date": branch.commit.commit.author.date.isoformat() if branch.commit.commit.author else None,
                "protected": branch.protected
            })

        return branch_list

    except Exception as e:
        return [{
            "error": f"Failed to list branches for {owner}/{repo}: {str(e)}",
            "details": "Check if the repository exists and is accessible"
        }]


@mcp.tool
def create_branch(owner: str, repo: str, branch_name: str, source_branch: str = "master") -> Dict[str, Any]:
    """
    Create a new branch in a GitHub repository.

    Args:
        owner: Repository owner (username or organization)
        repo: Repository name
        branch_name: Name of the new branch
        source_branch: Source branch to create from (default: "master")

    Returns:
        Created branch info with structured JSON output
    """
    try:
        if not branch_name.strip():
            return {
                "error": "Branch name cannot be empty"
            }

        repository = github_client.get_repo(f"{owner}/{repo}")

        # Get the source branch
        source = repository.get_branch(source_branch)

        # Create the new branch
        new_branch = repository.create_git_ref(
            f"refs/heads/{branch_name}", source.commit.sha)

        return {
            "name": branch_name,
            "source_branch": source_branch,
            "commit_sha": source.commit.sha,
            "ref": new_branch.ref,
            "url": new_branch.url,
            "message": f"Successfully created branch '{branch_name}' from '{source_branch}' in {owner}/{repo}"
        }

    except Exception as e:
        return {
            "error": f"Failed to create branch '{branch_name}' in {owner}/{repo}: {str(e)}",
            "details": "Check if you have write access and the source branch exists"
        }


@mcp.tool
def delete_branch(owner: str, repo: str, branch_name: str) -> Dict[str, Any]:
    """
    Delete a branch in a GitHub repository.

    Args:
        owner: Repository owner (username or organization)
        repo: Repository name
        branch_name: Name of the branch to delete

    Returns:
        Delete result with structured JSON output
    """
    try:
        if not branch_name.strip():
            return {
                "error": "Branch name cannot be empty"
            }

        repository = github_client.get_repo(f"{owner}/{repo}")

        # Delete the branch
        repository.get_git_ref(f"heads/{branch_name}").delete()

        return {
            "branch_name": branch_name,
            "deleted": True,
            "message": f"Successfully deleted branch '{branch_name}' in {owner}/{repo}"
        }

    except Exception as e:
        return {
            "error": f"Failed to delete branch '{branch_name}' in {owner}/{repo}: {str(e)}",
            "details": "Check if you have write access and the branch exists"
        }


@mcp.tool
def get_branch_info(owner: str, repo: str, branch_name: str) -> Dict[str, Any]:
    """
    Get detailed information about a specific branch.

    Args:
        owner: Repository owner (username or organization)
        repo: Repository name
        branch_name: Name of the branch

    Returns:
        Branch info with structured JSON output
    """
    try:
        if not branch_name.strip():
            return {
                "error": "Branch name cannot be empty"
            }

        repository = github_client.get_repo(f"{owner}/{repo}")
        branch = repository.get_branch(branch_name)

        return {
            "name": branch.name,
            "commit_sha": branch.commit.sha,
            "commit_message": branch.commit.commit.message,
            "commit_author": branch.commit.commit.author.name if branch.commit.commit.author else None,
            "commit_date": branch.commit.commit.author.date.isoformat() if branch.commit.commit.author else None,
            "protected": branch.protected,
            "protection_url": branch.protection_url,
            "html_url": f"https://github.com/{owner}/{repo}/tree/{branch_name}"
        }

    except Exception as e:
        return {
            "error": f"Failed to get branch info for '{branch_name}' in {owner}/{repo}: {str(e)}",
            "details": "Check if the branch exists and is accessible"
        }


def signal_handler(signum, frame):
    """Handle shutdown signals gracefully"""
    print(
        f"\n🛑 Received signal {signum}, shutting down gracefully...", file=sys.stderr)
    # Don't exit immediately, let the server finish current operations
    # The server will exit naturally when the client disconnects


if __name__ == "__main__":
    # Register signal handlers for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    try:
        print("🚀 Starting GitHub MCP Server...", file=sys.stderr)
        # Run the MCP server
        mcp.run()
    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user", file=sys.stderr)
        sys.exit(0)
    except Exception as e:
        print(f"❌ Server error: {e}", file=sys.stderr)
        sys.exit(1)
