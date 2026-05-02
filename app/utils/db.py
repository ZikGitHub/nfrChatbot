import aiosqlite
import json
from datetime import datetime
from pathlib import Path
from app.config import settings
from app.utils.logger import logger

class Database:
    def __init__(self):
        self.db_path = settings.metadata_db_path
        self._initialized = False

    async def initialize(self):
        if self._initialized:
            return
        
        async with aiosqlite.connect(self.db_path) as db:
            # Sessions table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Conversations table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT,
                    query TEXT,
                    response TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (session_id) REFERENCES sessions (session_id)
                )
            """)
            
            # Traces table (detailed execution logs)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS traces (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id INTEGER,
                    step_name TEXT,
                    input_data TEXT,
                    output_data TEXT,
                    latency_ms REAL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (conversation_id) REFERENCES conversations (id)
                )
            """)
            
            # Chunks used for a specific response
            await db.execute("""
                CREATE TABLE IF NOT EXISTS response_chunks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id INTEGER,
                    chunk_content TEXT,
                    url TEXT,
                    similarity_score REAL,
                    FOREIGN KEY (conversation_id) REFERENCES conversations (id)
                )
            """)
            
            await db.commit()
            logger.info(f"Relational database initialized at {self.db_path}")
            self._initialized = True

    async def create_session(self, session_id: str):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT OR IGNORE INTO sessions (session_id) VALUES (?)",
                (session_id,)
            )
            await db.execute(
                "UPDATE sessions SET last_active = CURRENT_TIMESTAMP WHERE session_id = ?",
                (session_id,)
            )
            await db.commit()

    async def create_conversation(self, session_id: str, query: str) -> int:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "INSERT INTO conversations (session_id, query) VALUES (?, ?)",
                (session_id, query)
            )
            await db.commit()
            return cursor.lastrowid

    async def update_conversation_response(self, conv_id: int, response: str):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE conversations SET response = ? WHERE id = ?",
                (response, conv_id)
            )
            await db.commit()

    async def add_trace(self, conv_id: int, step_name: str, input_data: any, output_data: any, latency_ms: float):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO traces (conversation_id, step_name, input_data, output_data, latency_ms) VALUES (?, ?, ?, ?, ?)",
                (
                    conv_id, 
                    step_name, 
                    json.dumps(input_data) if not isinstance(input_data, str) else input_data,
                    json.dumps(output_data) if not isinstance(output_data, str) else output_data,
                    latency_ms
                )
            )
            await db.commit()

    async def add_response_chunk(self, conv_id: int, content: str, url: str, score: float):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO response_chunks (conversation_id, chunk_content, url, similarity_score) VALUES (?, ?, ?, ?)",
                (conv_id, content, url, score)
            )
            await db.commit()

db_manager = Database()
