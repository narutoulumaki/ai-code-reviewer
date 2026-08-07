# AI Code Reviewer

A portfolio-quality AI Code Reviewer powered by Google Gemini and FastAPI.
It provides instant, structured code reviews with bug detection, security analysis, and actionable suggestions.

## Features

- **Multi-language support:** Python, JavaScript, Java, C++, Ruby.
- **Review Depths:** Quick Scan, Standard Review, Deep Audit.
- **Structured Output:** Predictable JSON structure via `google-genai` SDK schema enforcement.
- **Modern UI:** Professional dark-themed interface with severity badges and syntax-highlighted fixes.

## Project Structure

- `app/main.py`: FastAPI server and routes.
- `app/services/review_service.py`: Core Gemini integration and prompt engineering.
- `app/models.py`: Pydantic models for structured requests and responses.
- `app/templates/`: Jinja2 HTML templates.
- `app/static/`: CSS styles and JavaScript functionality.

## Setup Instructions

1. **Clone the repository:**
   ```bash
   git clone <repository_url>
   cd ai-code-reviewer
   ```

2. **Create a virtual environment and install dependencies:**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Environment Variables:**
   Create a `.env` file in the root directory and add your Gemini API key:
   ```env
   GEMINI_API_KEY=your_google_gemini_api_key_here
   ```

## Running the Application

Start the FastAPI development server:
```bash
python run.py
```

The application will be available at: **http://127.0.0.1:8000**

## Usage

1. Open the application in your browser.
2. Paste your source code into the editor.
3. Select the programming language.
4. Choose the desired review depth.
5. Click **Analyze Code** and wait for Gemini to process the review.
6. View the structured review results, including severity, categories, and suggested fixes!
