from sqlalchemy import text
from app.database import engine

with engine.connect() as conn:
    try:
        conn.execute(text("ALTER TABLE game_sessions ADD COLUMN current_path VARCHAR(64) NOT NULL DEFAULT ''"))
        conn.commit()
        print('ALTER TABLE applied')
    except Exception as e:
        print('ALTER TABLE failed:', e)
