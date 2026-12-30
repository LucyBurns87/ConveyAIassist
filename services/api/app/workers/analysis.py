"""Background job: run the AI review for a matter and record its status."""
import traceback

from app.core.db import conn
from app.services.review import analyse_matter_documents


def run_matter_analysis(matter_id: int):
    """Entry point for FastAPI BackgroundTasks; swap for a queue worker (Celery/RQ) at scale."""
    try:
        with conn() as c:
            c.execute("UPDATE matters SET review_status='processing', review_error=NULL WHERE id=?", (matter_id,))
        analyse_matter_documents(matter_id)
        with conn() as c:
            c.execute("UPDATE matters SET review_status='done' WHERE id=?", (matter_id,))
    except Exception as e:
        traceback.print_exc()
        with conn() as c:
            c.execute("UPDATE matters SET review_status='error', review_error=? WHERE id=?",
                      (f"{type(e).__name__}: {e}"[:500], matter_id))
