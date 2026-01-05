from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.models import Conversation, User

router = APIRouter(tags=["dashboard"])


@router.get("/db", response_class=HTMLResponse)
async def db_view(db: Session = Depends(get_db)):
    users = db.query(User).all()
    conversations = (
        db.query(Conversation)
        .order_by(Conversation.timestamp.desc())
        .limit(100)
        .all()
    )

    html = """
    <html lang="fa">
    <head>
        <meta charset="UTF-8">
        <title>Database Viewer</title>
        <style>
            body{font-family:tahoma;padding:20px}
            table{border-collapse:collapse;width:100%;margin-bottom:40px}
            th,td{border:1px solid #ccc;padding:6px;text-align:center}
            th{background:#eee}
            h2{margin-top:40px}
        </style>
    </head>
    <body>

    <h1>📦 Database Viewer</h1>

    <h2>👤 Users</h2>
    <table>
        <tr>
            <th>ID</th>
            <th>National ID</th>
            <th>Created</th>
        </tr>
    """

    for u in users:
        html += f"""
        <tr>
            <td>{u.id}</td>
            <td>{u.national_id}</td>
            <td>{getattr(u, 'created_at', '-')}</td>
        </tr>
        """

    html += """
    </table>

    <h2>💬 Conversations (Last 100)</h2>
    <table>
        <tr>
            <th>ID</th>
            <th>User ID</th>
            <th>User Message</th>
            <th>Bot Response</th>
            <th>Time</th>
        </tr>
    """

    for c in conversations:
        html += f"""
        <tr>
            <td>{c.id}</td>
            <td>{c.user_id}</td>
            <td>{c.user_message}</td>
            <td>{c.bot_response}</td>
            <td>{c.timestamp}</td>
        </tr>
        """

    html += """
    </table>
    </body>
    </html>
    """

    return HTMLResponse(content=html)

