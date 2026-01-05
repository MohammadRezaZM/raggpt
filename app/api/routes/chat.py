import json
import queue
import threading
import time
from typing import Optional
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.database import SessionLocal
from app.schemas import ChatMessage, UserLogin
from app.services.chat_service import ChatService

router = APIRouter(prefix="/api", tags=["chat"])


def _chat_with_progress(db: Session, national_id: str, message: str, enable_chatgpt: bool = False):
    """
    Generator function that yields progress updates and final response in real-time.
    Uses a queue for real-time communication between callback and generator.
    """
    progress_queue = queue.Queue()
    response_text = [None]
    timing_info = [None]
    error_occurred = [False]
    error_message = [None]
    total_start_time = [None]
    
    def progress_collector(step_name: str, duration: float, details: Optional[str] = None):
        """Collect progress updates and put them in queue"""
        progress_data = {
            "type": "progress",
            "step": step_name,
            "duration": round(duration * 1000, 2),  # Convert to milliseconds
            "details": details
        }
        progress_queue.put(progress_data)
    
    def run_chat():
        """Run chat in separate thread with new database session"""
        total_start_time[0] = time.time()
        # Create a new database session for this thread
        thread_db = SessionLocal()
        try:
            response_text[0], timing_info = ChatService.handle_chat(
                thread_db, national_id, message, enable_chatgpt=enable_chatgpt, progress_callback=progress_collector
            )
            thread_db.commit()
            total_duration = time.time() - total_start_time[0]
            progress_queue.put({
                "type": "total_time",
                "duration": round(total_duration * 1000, 2)
            })
            # Store timing info for final response
            progress_queue.put({
                "type": "timing_info",
                "timings": timing_info
            })
            progress_queue.put({"type": "done"})
        except ValueError as exc:
            thread_db.rollback()
            if str(exc) == "user_not_found":
                error_occurred[0] = True
                error_message[0] = "کاربر یافت نشد"
            else:
                error_occurred[0] = True
                error_message[0] = str(exc)
            progress_queue.put({"type": "done"})
        except Exception as e:
            thread_db.rollback()
            error_occurred[0] = True
            error_message[0] = str(e)
            progress_queue.put({"type": "done"})
        finally:
            thread_db.close()
    
    # Start chat in background thread
    chat_thread = threading.Thread(target=run_chat, daemon=True)
    chat_thread.start()
    
    # Yield progress updates as they come in real-time
    while True:
        try:
            update = progress_queue.get(timeout=0.1)
            if update.get("type") == "done":
                break
            elif update.get("type") == "timing_info":
                timing_info[0] = update.get("timings", {})
            
            yield f"data: {json.dumps(update, ensure_ascii=False)}\n\n"
        except queue.Empty:
            # Check if thread is still alive
            if not chat_thread.is_alive():
                break
            continue
    
    # Wait for thread to finish
    chat_thread.join(timeout=1)
    
    # Send error or final response
    if error_occurred[0]:
        error_data = {
            "type": "error",
            "message": error_message[0]
        }
        yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"
    else:
        final_data = {
            "type": "response",
            "response": response_text[0],
            "status": "success",
            "timings": timing_info[0] or {}
        }
        yield f"data: {json.dumps(final_data, ensure_ascii=False)}\n\n"
    
    yield "data: [DONE]\n\n"


@router.post("/chat")
async def chat_endpoint(
    data: ChatMessage,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    user = ChatService.ensure_user(db, data.national_id)
    if not user:
        raise HTTPException(status_code=401, detail="کاربر یافت نشد")

    # Return SSE stream
    return StreamingResponse(
        _chat_with_progress(db, data.national_id, data.message, data.enable_chatgpt),
        media_type="text/event-stream"
    )


@router.get("/history/{national_id}")
async def history(national_id: str, db: Session = Depends(get_db)):
    history_items = ChatService.fetch_history(db, national_id, limit=50)
    return {
        "conversations": [
            {
                "user_message": c.user_message,
                "bot_response": c.bot_response,
                "timestamp": c.timestamp.isoformat(),
            }
            for c in reversed(history_items)
        ]
    }


@router.post("/clear_history")
async def clear_history(data: UserLogin, db: Session = Depends(get_db)):
    user = ChatService.ensure_user(db, data.national_id)
    if not user:
        raise HTTPException(status_code=404, detail="کاربر یافت نشد")

    ChatService.clear_history(db, data.national_id)
    return {"status": "cleared"}

