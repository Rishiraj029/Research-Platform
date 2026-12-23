from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter(tags=["home"])


@router.get("/", response_class=HTMLResponse, include_in_schema=False)
def welcome_page() -> str:
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>FastAPI Service</title>
        <style>
            * { box-sizing: border-box; margin: 0; padding: 0; }
            body {
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
                background: #0f172a;
                color: #f8fafc;
                display: flex;
                justify-content: center;
                align-items: center;
                min-height: 100vh;
            }
            .sticker {
                background: linear-gradient(145deg, #1e293b, #0f172a);
                border: 1px solid #334155;
                border-radius: 20px;
                padding: 2.5rem;
                max-width: 440px;
                width: 90%;
                box-shadow: 0 20px 40px rgba(0, 0, 0, 0.4);
                text-align: center;
            }
            .badge {
                display: inline-flex;
                align-items: center;
                gap: 8px;
                background: rgba(16, 185, 129, 0.12);
                color: #34d399;
                border: 1px solid rgba(52, 211, 153, 0.3);
                padding: 6px 14px;
                border-radius: 999px;
                font-size: 0.85rem;
                font-weight: 600;
                margin-bottom: 1.25rem;
            }
            .dot {
                width: 8px;
                height: 8px;
                background: #10b981;
                border-radius: 50%;
                box-shadow: 0 0 8px #10b981;
            }
            h1 {
                font-size: 1.75rem;
                margin-bottom: 0.6rem;
                letter-spacing: -0.02em;
            }
            p {
                color: #94a3b8;
                font-size: 0.95rem;
                line-height: 1.5;
                margin-bottom: 1.75rem;
            }
            .links {
                display: flex;
                gap: 12px;
                justify-content: center;
            }
            a {
                text-decoration: none;
                padding: 10px 18px;
                border-radius: 10px;
                font-weight: 600;
                font-size: 0.9rem;
                transition: transform 0.15s ease, opacity 0.15s ease;
            }
            a:hover { transform: translateY(-2px); opacity: 0.9; }
            .btn-primary {
                background: #10b981;
                color: #064e3b;
            }
            .btn-secondary {
                background: #1e293b;
                color: #e2e8f0;
                border: 1px solid #334155;
            }
        </style>
    </head>
    <body>
        <div class="sticker">
            <div class="badge"><span class="dot"></span> System Online</div>
            <h1>⚡ FastAPI Backend</h1>
            <p>Your API server is up and running smoothly.
            Explore endpoints or test requests using the interactive docs below.</p>
            <div class="links">
                <a href="/docs" class="btn-primary">Swagger Docs</a>
                <a href="/redoc" class="btn-secondary">ReDoc</a>
            </div>
        </div>
    </body>
    </html>
    """
