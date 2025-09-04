#!/usr/bin/env python3
"""
Test script for the GitHub MCP server tools
"""

import os
from dotenv import load_dotenv
from github import Github, Auth

# Load environment variables
load_dotenv()

# Get GitHub token
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
if not GITHUB_TOKEN:
    print("❌ Please set GITHUB_TOKEN in your .env file")
    exit(1)

# Initialize GitHub client
github_client = Github(auth=Auth.Token(GITHUB_TOKEN))


def test_list_repos(username: str):
    """Test the list_repos functionality"""
    print(f"\n🔍 Testing list_repos for user: {username}")
    try:
        user = github_client.get_user(username)
        repos = user.get_repos()

        print(f"Found {repos.totalCount} repositories:")
        for repo in repos[:5]:  # Show first 5 repos
            print(f"  📦 {repo.name} - {repo.description or 'No description'}")
            print(
                f"     🌟 Stars: {repo.stargazers_count} | 🔤 Language: {repo.language or 'N/A'}")
        print("✅ list_repos test passed!")

    except Exception as e:
        print(f"❌ list_repos test failed: {e}")


def test_list_issues(owner: str, repo: str):
    """Test the list_issues functionality"""
    print(f"\n🔍 Testing list_issues for {owner}/{repo}")
    try:
        repository = github_client.get_repo(f"{owner}/{repo}")
        issues = repository.get_issues(state="open")

        print(f"Found {issues.totalCount} open issues:")
        for issue in issues[:3]:  # Show first 3 issues
            if not issue.pull_request:  # Skip PRs
                print(f"  🐛 #{issue.number} - {issue.title}")
                print(
                    f"     👤 By: {issue.user.login} | 📅 Created: {issue.created_at.date()}")
        print("✅ list_issues test passed!")

    except Exception as e:
        print(f"❌ list_issues test failed: {e}")


def test_create_issue(owner: str, repo: str):
    """Test the create_issue functionality"""
    print(f"\n🔍 Testing create_issue for {owner}/{repo}")
    try:
        repository = github_client.get_repo(f"{owner}/{repo}")

        # Create a test issue
        issue = repository.create_issue(
            title="Test Issue from MCP Server",
            body="This is a test issue created by the GitHub MCP server."
        )

        print(f"✅ Created issue #{issue.number}: {issue.title}")
        print(f"   🔗 URL: {issue.html_url}")

        # Close the test issue immediately
        issue.edit(state="closed")
        print("   🗂️  Test issue closed")

    except Exception as e:
        print(f"❌ create_issue test failed: {e}")


if __name__ == "__main__":
    print("🚀 Testing GitHub MCP Server Tools")
    print("=" * 40)

    # Test with a public repository (GitHub's own repo)
    test_list_repos("github")
    test_list_issues("github", "gitignore")

    # Uncomment the line below to test issue creation (requires write access)
    # test_create_issue("your-username", "your-repo")

    print("\n🎉 All tests completed!")
