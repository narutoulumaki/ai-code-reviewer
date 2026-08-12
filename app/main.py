"""FastAPI application — routes and server configuration."""
from __future__ import annotations

import logging
from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.models import SUPPORTED_LANGUAGES, ReviewDepth
from app.services.review_service import review_code

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(
    title="AI Code Reviewer",
    description="Gemini-powered code review tool",
    version="1.0.0",
)

# Static files & templates
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")

# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

from app.routers import github
app.include_router(github.router)



@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Render the code input form."""
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "languages": SUPPORTED_LANGUAGES,
            "depths": [d.value for d in ReviewDepth],
        },
    )


@app.post("/review", response_class=HTMLResponse)
async def submit_review(
    request: Request,
    code: str = Form(...),
    language: str = Form(...),
    review_depth: str = Form(...),
):
    """Accept code submission, run Gemini review, render results."""
    logger.info(
        "Review request: language=%s  depth=%s  code_length=%d",
        language,
        review_depth,
        len(code),
    )

    # Validate inputs
    if not code.strip():
        return templates.TemplateResponse(
            request,
            "index.html",
            {
                "languages": SUPPORTED_LANGUAGES,
                "depths": [d.value for d in ReviewDepth],
                "error": "Please paste some code to review.",
                "submitted_code": code,
                "selected_language": language,
                "selected_depth": review_depth,
            },
        )

    if language not in SUPPORTED_LANGUAGES:
        language = "Python"

    if review_depth not in [d.value for d in ReviewDepth]:
        review_depth = ReviewDepth.STANDARD.value

    # Call the shared review service
    review = await review_code(
        code=code,
        language=language,
        review_depth=review_depth,
    )

    return templates.TemplateResponse(
        request,
        "results.html",
        {
            "review": review,
            "language": language,
            "review_depth": review_depth,
            "code": code,
        },
    )
