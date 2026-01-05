from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.api.routes import admin, auth, chat, db_view, health, rag
from app.core.database import Base, engine
from app.models import user  # noqa: F401

ROOT_DIR = Path(__file__).resolve().parents[1]
STATIC_DIR = ROOT_DIR / "static"
TEMPLATES_DIR = ROOT_DIR / "templates"

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Samiz AI Chatbot (Local LLM)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


@app.get("/", response_class=RedirectResponse)
async def home():
    # Redirect root to the main chat page rendered from templates
    return RedirectResponse("/chat")


@app.get("/chat")
async def chat_page(request: Request):
    """
    Render the main chat UI.
    """
    return templates.TemplateResponse("chat.html", {"request": request})


@app.get("/admin")
async def admin_page(request: Request):
    """
    Render the admin panel.
    """
    return templates.TemplateResponse("admin.html", {"request": request})


@app.get("/admin")
async def admin_page(request: Request):
    """
    Render the admin panel page.
    """
    return templates.TemplateResponse("admin.html", {"request": request})


app.include_router(health.router)
app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(db_view.router)
app.include_router(rag.router)
app.include_router(admin.router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)

