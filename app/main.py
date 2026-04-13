from fastapi import FastAPI, HTTPException
from app.database import get_connection, init_db
from app.models import MessageCreate, MessageResponse

app = FastAPI(title="Messaging API")


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/health")
def health_check():
    try:
        conn = get_connection()
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
        conn.close()
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Unhealthy: {e}")


@app.post("/messages", response_model=MessageResponse, status_code=201)
def create_message(message: MessageCreate):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO messages (sender, recipient, content)
                VALUES (%s, %s, %s)
                RETURNING id, sender, recipient, content, created_at
                """,
                (message.sender, message.recipient, message.content),
            )
            new_message = cur.fetchone()
        conn.commit()
        return new_message
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()


@app.get("/messages", response_model=list[MessageResponse])
def list_messages():
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id, sender, recipient, content, created_at FROM messages ORDER BY created_at DESC")
            return cur.fetchall()
    finally:
        conn.close()


@app.delete("/messages/{message_id}", status_code=204)
def delete_message(message_id: int):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM messages WHERE id = %s RETURNING id", (message_id,))
            deleted = cur.fetchone()
        if not deleted:
            raise HTTPException(status_code=404, detail="Message not found")
        conn.commit()
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()
