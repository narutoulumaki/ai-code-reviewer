import hmac
import hashlib
import logging
from fastapi import APIRouter, Header, Request, HTTPException, BackgroundTasks

from app.config import settings
from app.services import github_service, review_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/github", tags=["github"])

def verify_signature(payload: bytes, signature: str) -> bool:
    """Verify GitHub webhook signature using HMAC-SHA256."""
    if not settings.github_webhook_secret:
        logger.warning("GitHub webhook secret not configured. Skipping validation.")
        return True # For testing when secret isn't set
        
    if not signature:
        return False
        
    secret_bytes = settings.github_webhook_secret.encode('utf-8')
    mac = hmac.new(secret_bytes, msg=payload, digestmod=hashlib.sha256)
    expected_signature = "sha256=" + mac.hexdigest()
    return hmac.compare_digest(expected_signature, signature)

async def process_pull_request(owner: str, repo: str, pull_number: int, action: str):
    """Background task to fetch diff and review the PR."""
    logger.info(f"Processing PR {owner}/{repo}#{pull_number} (action: {action})")
    
    # 1. Fetch Diff
    diff = github_service.fetch_pr_diff(owner, repo, pull_number)
    if not diff:
        logger.error(f"Could not fetch diff for {owner}/{repo}#{pull_number}")
        return
        
    # 2. Determine Language (Simple heuristic based on diff)
    language = "Python" # Default
    if ".js" in diff or ".jsx" in diff or ".ts" in diff:
        language = "JavaScript"
    elif ".java" in diff:
        language = "Java"
    elif ".cpp" in diff or ".hpp" in diff or ".cc" in diff or ".h" in diff:
        language = "C++"
    elif ".rb" in diff:
        language = "Ruby"
        
    # 3. Call Review Service
    logger.info(f"Reviewing diff for {owner}/{repo}#{pull_number} as {language}")
    review = await review_service.review_code(
        code=diff,
        language=language,
        review_depth="Standard Review",
        context=f"Reviewing PR {pull_number} in {owner}/{repo}",
        is_pr_review=True
    )
    
    # 4. Post Review back to GitHub
    if review.is_error:
        logger.error(f"Review failed for {owner}/{repo}#{pull_number}: {review.summary}")
    else:
        success = github_service.post_pr_review(owner, repo, pull_number, review)
        if success:
            logger.info(f"Review posted successfully for {owner}/{repo}#{pull_number}")

@router.post("/webhook")
async def github_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_hub_signature_256: str = Header(None),
    x_github_event: str = Header(None)
):
    """Handle incoming GitHub webhooks."""
    payload = await request.body()
    
    # Validate signature
    if not verify_signature(payload, x_hub_signature_256):
        raise HTTPException(status_code=401, detail="Invalid signature")
        
    if x_github_event != "pull_request":
        return {"status": "ignored", "reason": "Not a pull_request event"}
        
    data = await request.json()
    action = data.get("action")
    
    # We only care about opened or synchronize (new commits)
    if action not in ["opened", "synchronize"]:
        return {"status": "ignored", "reason": f"Action '{action}' ignored"}
        
    pull_request = data.get("pull_request", {})
    pull_number = pull_request.get("number")
    repo_data = data.get("repository", {})
    owner = repo_data.get("owner", {}).get("login")
    repo = repo_data.get("name")
    
    if not all([owner, repo, pull_number]):
        raise HTTPException(status_code=400, detail="Missing required PR data")
        
    # Run in background so we don't timeout the webhook
    background_tasks.add_task(process_pull_request, owner, repo, pull_number, action)
    
    return {"status": "accepted", "message": "PR review queued"}
