/**
 * AI Code Reviewer — Frontend JavaScript
 * Handles form validation, loading state, line numbers, and tab support.
 */
(function () {
    'use strict';

    // -----------------------------------------------------------------------
    // DOM References
    // -----------------------------------------------------------------------
    const form = document.getElementById('review-form');
    const textarea = document.getElementById('code-input');
    const linesEl = document.getElementById('editor-lines');
    const submitBtn = document.getElementById('submit-btn');

    // -----------------------------------------------------------------------
    // Line Numbers
    // -----------------------------------------------------------------------
    function updateLineNumbers() {
        if (!textarea || !linesEl) return;
        const lines = textarea.value.split('\n');
        const count = lines.length;
        let html = '';
        for (let i = 1; i <= count; i++) {
            html += i + '\n';
        }
        linesEl.textContent = html;
    }

    if (textarea) {
        textarea.addEventListener('input', updateLineNumbers);
        textarea.addEventListener('scroll', () => {
            if (linesEl) {
                linesEl.scrollTop = textarea.scrollTop;
            }
        });
        // Initial render
        updateLineNumbers();
    }

    // -----------------------------------------------------------------------
    // Tab Support in Textarea
    // -----------------------------------------------------------------------
    if (textarea) {
        textarea.addEventListener('keydown', (e) => {
            if (e.key === 'Tab') {
                e.preventDefault();
                const start = textarea.selectionStart;
                const end = textarea.selectionEnd;
                textarea.value =
                    textarea.value.substring(0, start) +
                    '    ' +
                    textarea.value.substring(end);
                textarea.selectionStart = textarea.selectionEnd = start + 4;
                updateLineNumbers();
            }
        });
    }

    // -----------------------------------------------------------------------
    // Form Submission — Loading State
    // -----------------------------------------------------------------------
    if (form) {
        form.addEventListener('submit', (e) => {
            // Validate code is not empty
            if (!textarea.value.trim()) {
                e.preventDefault();
                textarea.focus();
                return;
            }

            // Show loading state on button
            if (submitBtn) {
                submitBtn.classList.add('is-loading');
                submitBtn.disabled = true;
            }

            // Show loading overlay
            showLoadingOverlay();
        });
    }

    // -----------------------------------------------------------------------
    // Loading Overlay
    // -----------------------------------------------------------------------
    function showLoadingOverlay() {
        // Create overlay if it doesn't exist
        let overlay = document.querySelector('.loading-overlay');
        if (!overlay) {
            overlay = document.createElement('div');
            overlay.className = 'loading-overlay';
            overlay.innerHTML = `
                <div class="loading-overlay__spinner"></div>
                <p class="loading-overlay__text">Analyzing your code with Gemini...</p>
            `;
            document.body.appendChild(overlay);
        }
        // Small delay for smooth animation
        requestAnimationFrame(() => {
            overlay.classList.add('is-visible');
        });
    }

    // -----------------------------------------------------------------------
    // Issue card collapse/expand all (keyboard shortcut)
    // -----------------------------------------------------------------------
    document.addEventListener('keydown', (e) => {
        // Alt+C to collapse all, Alt+E to expand all
        if (e.altKey && e.key === 'c') {
            document.querySelectorAll('.issue-card').forEach((card) => {
                card.classList.add('collapsed');
            });
        }
        if (e.altKey && e.key === 'e') {
            document.querySelectorAll('.issue-card').forEach((card) => {
                card.classList.remove('collapsed');
            });
        }
    });
})();
