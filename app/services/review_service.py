"""Gemini-powered code review service.

This module is the core review engine. It is designed to be reused by both
the web UI (Stage 1) and the GitHub PR integration (Stage 2).
"""
from __future__ import annotations

import json
import logging
from typing import Any

from google import genai
from google.genai import types

from app.config import settings
from app.models import (
    Category,
    IssueCounts,
    ReviewIssue,
    ReviewResponse,
    Severity,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Gemini client (singleton)
# ---------------------------------------------------------------------------

_client: genai.Client | None = None


def _get_client() -> genai.Client:
    """Return a cached Gemini client instance."""
    global _client
    if _client is None:
        _client = genai.Client(api_key=settings.gemini_api_key)
    return _client


# ---------------------------------------------------------------------------
# Language-specific review guidance
# ---------------------------------------------------------------------------

LANGUAGE_GUIDANCE: dict[str, str] = {
    "Python": (
        "Focus on Python-specific concerns:\n"
        "- PEP 8 style violations and naming conventions\n"
        "- Type hint usage and correctness\n"
        "- Mutable default arguments (e.g. def f(x=[]))\n"
        "- Improper exception handling (bare except, catching Exception too broadly)\n"
        "- Security risks: use of eval(), exec(), pickle with untrusted data, SQL injection via string formatting\n"
        "- Resource leaks (files, connections not using context managers)\n"
        "- Inefficient patterns (e.g. string concatenation in loops, unnecessary list copies)\n"
        "- Global state and thread safety issues\n"
    ),
    "JavaScript": (
        "Focus on JavaScript-specific concerns:\n"
        "- XSS vulnerabilities (innerHTML, document.write, unsanitized user input)\n"
        "- Prototype pollution risks\n"
        "- Use of == instead of === (type coercion bugs)\n"
        "- Async/await pitfalls (unhandled promise rejections, race conditions)\n"
        "- Variable hoisting issues (var vs let/const)\n"
        "- Memory leaks (event listeners not removed, closures holding references)\n"
        "- Callback hell and improper error handling\n"
        "- Security: eval(), Function constructor, unsafe regex\n"
    ),
    "Java": (
        "Focus on Java-specific concerns:\n"
        "- NullPointerException risks (missing null checks)\n"
        "- Resource leaks (streams, connections not in try-with-resources)\n"
        "- Thread safety issues (unsynchronized shared mutable state)\n"
        "- Checked vs unchecked exception handling\n"
        "- Improper equals/hashCode implementations\n"
        "- Security: SQL injection, deserialization vulnerabilities, XXE\n"
        "- Inefficient string operations (concatenation in loops vs StringBuilder)\n"
        "- Proper use of generics and avoiding raw types\n"
    ),
    "C++": (
        "Focus on C++-specific concerns:\n"
        "- Memory leaks (raw new/delete without RAII or smart pointers)\n"
        "- Buffer overflows and out-of-bounds access\n"
        "- Undefined behavior (dangling pointers, use-after-free, signed overflow)\n"
        "- RAII violations and resource management\n"
        "- Rule of Three/Five/Zero violations\n"
        "- Security: format string vulnerabilities, integer overflow\n"
        "- Const correctness\n"
        "- Move semantics misuse\n"
        "- Thread safety with shared data\n"
    ),
    "Ruby": (
        "Focus on Ruby-specific concerns:\n"
        "- Method visibility (public/private/protected misuse)\n"
        "- Block, Proc, and Lambda usage issues\n"
        "- Security: mass assignment, SQL injection, command injection via system()/backticks\n"
        "- Symbol DoS (converting untrusted input to symbols in older Ruby)\n"
        "- Monkey patching risks\n"
        "- Proper exception handling (rescue StandardError vs Exception)\n"
        "- N+1 query patterns (Rails)\n"
        "- Idiomatic Ruby style violations\n"
    ),
}

# ---------------------------------------------------------------------------
# Depth-specific instructions
# ---------------------------------------------------------------------------

DEPTH_INSTRUCTIONS: dict[str, str] = {
    "Quick Scan": (
        "Perform a QUICK SCAN of the code. Focus ONLY on:\n"
        "- Obvious bugs that would cause crashes or incorrect behavior\n"
        "- Serious security vulnerabilities\n"
        "- Critical performance problems\n"
        "Do NOT report minor style issues or nitpicks. "
        "Only report issues that genuinely matter. "
        "Aim for fewer, higher-severity findings."
    ),
    "Standard Review": (
        "Perform a STANDARD CODE REVIEW. Examine the code for:\n"
        "- Bugs and logical errors\n"
        "- Security vulnerabilities\n"
        "- Performance problems\n"
        "- Code maintainability and readability\n"
        "- Style and best-practice violations\n"
        "Provide a balanced review covering all categories."
    ),
    "Deep Audit": (
        "Perform a DEEP AUDIT of the code. Be thorough and examine:\n"
        "- All bugs, including subtle edge cases and boundary conditions\n"
        "- Security vulnerabilities, including indirect attack vectors\n"
        "- Performance issues, including algorithmic complexity\n"
        "- Code maintainability, coupling, and design concerns\n"
        "- Style, naming, and documentation\n"
        "- Potential race conditions and concurrency issues\n"
        "- Error handling completeness\n"
        "- Scalability concerns\n"
        "Be exhaustive. Report even lower-severity issues."
    ),
}

# ---------------------------------------------------------------------------
# Prompt builder
# ---------------------------------------------------------------------------


def _build_prompt(
    code: str,
    language: str,
    review_depth: str,
    context: str | None = None,
    is_pr_review: bool = False,
) -> str:
    """Build the full review prompt for Gemini."""
    lang_guidance = LANGUAGE_GUIDANCE.get(language, "")
    depth_instruction = DEPTH_INSTRUCTIONS.get(review_depth, DEPTH_INSTRUCTIONS["Standard Review"])

    pr_context = ""
    if is_pr_review and context:
        pr_context = (
            f"\n\nADDITIONAL CONTEXT — This is a Pull Request review.\n"
            f"PR Context:\n{context}\n"
            f"Focus your review on the CHANGED code. "
            f"Consider how the changes interact with the surrounding code.\n"
        )

    prompt = f"""You are an expert {language} code reviewer performing a code review.

{depth_instruction}

{lang_guidance}
{pr_context}
Analyze the following {language} code and return a structured JSON review.

For each issue found, provide:
- severity: one of "Critical", "High", "Medium", "Low"
- category: one of "Bug", "Security", "Performance", "Code Quality", "Style"
- title: a short descriptive title for the issue
- description: a detailed explanation of the issue and why it matters
- line_number: the line number where the issue occurs (null if not applicable)
- suggested_fix: a suggested fix or improvement (can be code or a description)

Also provide:
- summary: a brief overall summary of the code quality
- total_issues: the total number of issues found
- issue_counts: an object with counts for each severity level (critical, high, medium, low)

If the code is well-written and has no issues, return an empty issues list with a positive summary.

CODE TO REVIEW:
```{language.lower()}
{code}
```"""
    return prompt


# ---------------------------------------------------------------------------
# Response schema for Gemini structured output
# ---------------------------------------------------------------------------

RESPONSE_SCHEMA = types.Schema(
    type=types.Type.OBJECT,
    properties={
        "summary": types.Schema(type=types.Type.STRING),
        "total_issues": types.Schema(type=types.Type.INTEGER),
        "issue_counts": types.Schema(
            type=types.Type.OBJECT,
            properties={
                "critical": types.Schema(type=types.Type.INTEGER),
                "high": types.Schema(type=types.Type.INTEGER),
                "medium": types.Schema(type=types.Type.INTEGER),
                "low": types.Schema(type=types.Type.INTEGER),
            },
            required=["critical", "high", "medium", "low"],
        ),
        "issues": types.Schema(
            type=types.Type.ARRAY,
            items=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "severity": types.Schema(
                        type=types.Type.STRING,
                        enum=["Critical", "High", "Medium", "Low"],
                    ),
                    "category": types.Schema(
                        type=types.Type.STRING,
                        enum=["Bug", "Security", "Performance", "Code Quality", "Style"],
                    ),
                    "title": types.Schema(type=types.Type.STRING),
                    "description": types.Schema(type=types.Type.STRING),
                    "line_number": types.Schema(
                        type=types.Type.INTEGER, nullable=True
                    ),
                    "suggested_fix": types.Schema(type=types.Type.STRING),
                },
                required=["severity", "category", "title", "description", "suggested_fix"],
            ),
        ),
    },
    required=["summary", "total_issues", "issue_counts", "issues"],
)


# ---------------------------------------------------------------------------
# Core review function
# ---------------------------------------------------------------------------


async def review_code(
    code: str,
    language: str,
    review_depth: str,
    context: str | None = None,
    is_pr_review: bool = False,
) -> ReviewResponse:
    """Send code to Gemini for review and return a validated ReviewResponse.

    This is the single entry point for ALL code reviews — web UI and GitHub.

    Args:
        code: The source code to review.
        language: Programming language (e.g. "Python", "JavaScript").
        review_depth: One of "Quick Scan", "Standard Review", "Deep Audit".
        context: Optional additional context (used for PR reviews in Stage 2).
        is_pr_review: Whether this is a PR review (Stage 2).

    Returns:
        A validated ReviewResponse with structured findings.
    """
    prompt = _build_prompt(code, language, review_depth, context, is_pr_review)
    client = _get_client()

    try:
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=RESPONSE_SCHEMA,
                temperature=0.2,
            ),
        )

        # Parse the JSON response
        raw_text = response.text
        if not raw_text:
            logger.warning("Gemini returned an empty response")
            return _error_response("Gemini returned an empty response.")

        data: dict[str, Any] = json.loads(raw_text)

        # Validate through Pydantic
        review = _validate_response(data)
        return review

    except json.JSONDecodeError as exc:
        logger.error("Failed to parse Gemini JSON response: %s", exc)
        return _error_response(
            "The AI returned a malformed response. Please try again."
        )
    except Exception as exc:
        logger.error("Gemini API error: %s", exc, exc_info=True)
        return _error_response(f"An error occurred while contacting Gemini: {exc}")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _validate_response(data: dict[str, Any]) -> ReviewResponse:
    """Validate and normalize the raw JSON into a ReviewResponse."""
    try:
        issues = []
        for item in data.get("issues", []):
            # Normalize severity/category to valid enum values
            try:
                issue = ReviewIssue(
                    severity=item.get("severity", "Medium"),
                    category=item.get("category", "Code Quality"),
                    title=item.get("title", "Untitled Issue"),
                    description=item.get("description", ""),
                    line_number=item.get("line_number"),
                    suggested_fix=item.get("suggested_fix", ""),
                )
                issues.append(issue)
            except Exception as exc:
                logger.warning("Skipping malformed issue: %s — %s", item, exc)
                continue

        # Recompute counts from actual issues to ensure consistency
        counts = IssueCounts(
            critical=sum(1 for i in issues if i.severity == Severity.CRITICAL),
            high=sum(1 for i in issues if i.severity == Severity.HIGH),
            medium=sum(1 for i in issues if i.severity == Severity.MEDIUM),
            low=sum(1 for i in issues if i.severity == Severity.LOW),
        )

        return ReviewResponse(
            summary=data.get("summary", "Review completed."),
            issues=issues,
            issue_counts=counts,
            total_issues=len(issues),
        )
    except Exception as exc:
        logger.error("Failed to validate review response: %s", exc)
        return _error_response("Failed to process the review results.")


def _error_response(message: str) -> ReviewResponse:
    """Return a ReviewResponse representing an error state."""
    return ReviewResponse(
        summary=message,
        issues=[],
        issue_counts=IssueCounts(),
        total_issues=0,
        is_error=True,
    )
