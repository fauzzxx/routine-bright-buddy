import os
import logging
from dotenv import load_dotenv

# Load env before importing modules that read env at import time
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

try:
    from .huggingface_client import generate_animation
    from .storage import upload_video_and_get_public_url
except ImportError:
    # Fallback when running as a module (uvicorn main:app from server dir)
    from huggingface_client import generate_animation
    from storage import upload_video_and_get_public_url

app = FastAPI(title="Routine Bright Animation Backend")

BACKEND_CORS_ORIGIN = os.getenv("BACKEND_CORS_ORIGIN", "*")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[BACKEND_CORS_ORIGIN, "http://localhost:5173", "http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve generated videos as static files so the frontend can play them
VIDEOS_DIR = os.path.join(os.path.dirname(__file__), "videos")
os.makedirs(VIDEOS_DIR, exist_ok=True)
app.mount("/videos", StaticFiles(directory=VIDEOS_DIR), name="videos")


@app.post("/generate-animation")
async def generate_animation_endpoint(
    prompt: str = Query(..., description="Flashcard text, e.g., 'Brush your teeth'"),
    request: Request = None,
):
    """
    Generate a short animation video via Hugging Face text-to-video model.
    Returns either a local file path or a public URL if Supabase is configured.
    """
    try:
        local_path = await generate_animation(prompt)

        # Optional: Upload to Supabase Storage if configured
        supabase_url = os.getenv("SUPABASE_URL")
        supabase_key = os.getenv("SUPABASE_SERVICE_KEY")
        enable_upload = os.getenv("ENABLE_SUPABASE_UPLOAD", "false").lower() in ("1", "true", "yes")
        public_url: str | None = None
        if enable_upload and supabase_url and supabase_key:
            storage_path = os.path.join("generated", os.path.basename(local_path)).replace("\\", "/")
            with open(local_path, "rb") as f:
                content = f.read()
            public_url = upload_video_and_get_public_url(storage_path, content, content_type="video/mp4")
        # If not uploaded to Supabase, return a URL to the local static file mount
        if not public_url:
            base = str(request.base_url).rstrip("/") if request else ""
            filename = os.path.basename(local_path)
            public_url = f"{base}/videos/{filename}" if base else f"/videos/{filename}"

        return {"video_path": public_url}
    except Exception as e:
        logging.exception("Error in /generate-animation endpoint")
        raise HTTPException(status_code=500, detail=str(e))