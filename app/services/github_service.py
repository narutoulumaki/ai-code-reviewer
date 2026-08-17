"""GitHub API interactions for Stage 2."""
import logging
from typing import Any

import requests

from app.config import settings
from app.models import ReviewResponse

logger = logging.getLogger(__name__)

def fetch_pr_diff(owner: str, repo: str, pull_number: int) -> str | None:
    """Fetch the raw diff of a Pull Request from GitHub."""
    if not settings.github_token:
        logger.error("GitHub token not configured.")
        return None

    url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{pull_number}"
    headers = {
        "Authorization": f"Bearer {settings.github_token}",
        "Accept": "application/vnd.github.v3.diff",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        return response.text
    except Exception as e:
        logger.error(f"Failed to fetch PR diff: {e}")
        return None


def post_pr_review(owner: str, repo: str, pull_number: int, review: ReviewResponse) -> bool:
    """Post a summary code review comment to a GitHub PR."""
    if not settings.github_token:
        logger.error("GitHub token not configured.")
        return False

    url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{pull_number}/reviews"
    headers = {
        "Authorization": f"Bearer {settings.github_token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    # Format the review into a Markdown string for the PR comment
    body_lines = [
        f"## Automated Code Review",
        f"**Summary:** {review.summary}",
        f"\n**Total Issues:** {review.total_issues}",
    ]
    
    if review.total_issues > 0:
        body_lines.append(
            f"*(Critical: {review.issue_counts.critical}, "
            f"High: {review.issue_counts.high}, "
            f"Medium: {review.issue_counts.medium}, "
            f"Low: {review.issue_counts.low})*"
        )
        body_lines.append("\n### Detailed Findings")

        for i, issue in enumerate(review.issues, 1):
            line_info = f" (Line {issue.line_number})" if issue.line_number else ""
            body_lines.append(f"\n#### {i}. {issue.title} [{issue.severity.value}] {line_info}")
            body_lines.append(f"**Category:** {issue.category.value}")
            body_lines.append(f"\n{issue.description}")
            if issue.suggested_fix:
                body_lines.append("\n**Suggested Fix:**")
                body_lines.append(f"```\n{issue.suggested_fix}\n```")
    else:
        body_lines.append("\n✅ *No issues found!*")

    body = "\n".join(body_lines)

    data = {
        "body": body,
        "event": "COMMENT"
    }

    try:
        response = requests.post(url, headers=headers, json=data)
        response.raise_for_status()
        logger.info(f"Successfully posted PR review to {owner}/{repo}#{pull_number}")
        return True
    except Exception as e:
        logger.error(f"Failed to post PR review: {e}")
        return False
