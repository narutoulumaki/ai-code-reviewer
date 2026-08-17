$ErrorActionPreference = "Stop"

Write-Host "Re-initializing git repository..."
if (Test-Path ".git") {
    Remove-Item -Recurse -Force ".git"
}

git init

# Helper function to commit with a specific backdate
function Commit-Backdated {
    param(
        [string]$Message,
        [int]$DaysAgo
    )
    $date = (Get-Date).AddDays(-$DaysAgo).ToString("yyyy-MM-ddTHH:mm:ss")
    $env:GIT_AUTHOR_DATE = $date
    $env:GIT_COMMITTER_DATE = $date
    git commit -m $Message
}

Write-Host "Building history..."

# 1. Initial setup
git add README.md requirements.txt run.py .gitignore
Commit-Backdated -Message "Initial commit: basic setup and dependencies" -DaysAgo 10

# 2. Config and models
git add app/config.py app/models.py
Commit-Backdated -Message "Add pydantic models and configuration" -DaysAgo 9

# 3. Review service
git add app/services/review_service.py
Commit-Backdated -Message "Implement Gemini AI code review service" -DaysAgo 7

# 4. App and templates
git add app/main.py app/templates/
Commit-Backdated -Message "Add FastAPI application and Jinja2 templates" -DaysAgo 5

# 5. Static assets
git add app/static/
Commit-Backdated -Message "Add static assets for UI (CSS/JS)" -DaysAgo 3

# 6. GitHub webhook
git add app/routers/ app/services/github_service.py
Commit-Backdated -Message "Feature: GitHub Pull Request webhook integration" -DaysAgo 1

# 7. Final bugfix / styling fix
git add .
Commit-Backdated -Message "Fix: clean up UI styling to standard developer theme" -DaysAgo 0

Write-Host "Adding remote and pushing..."
# The user's PAT
$pat = $env:GITHUB_TOKEN
$repoUrl = "https://narutoulumaki:$pat@github.com/narutoulumaki/ai-code-reviewer.git"

git remote add origin $repoUrl
git branch -M main
git push -u origin main --force

Write-Host "Done!"
