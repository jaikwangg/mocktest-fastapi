import asyncpg
import logging
from .config import settings
from typing import Optional


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Database:
    def __init__(self):
        self.pool: Optional[asyncpg.Pool] = None
        
    async def connect(self):
        try:
            self.pool = await asyncpg.create_pool(dsn=settings.DATABASE_URL)
            logger.info("Database connection pool established.")
        except Exception as e:
            logger.error(f"Failed to create pool: {e}")
            raise

    async def disconnect(self):
        if self.pool:
            await self.pool.close()
            logger.info("Database connection pool closed.")

    async def initialize_schema(self):
        if self.pool is None:
            raise RuntimeError("Database pool is not initialized")
    
        ddl = """
        CREATE TABLE IF NOT EXISTS appointments (
            id SERIAL PRIMARY KEY,
            patient_id VARCHAR(50) NOT NULL,
            app_date DATE NOT NULL,
            status VARCHAR(20),
            fee NUMERIC CHECK (fee >= 0),
            CONSTRAINT unique_patient_appointment UNIQUE (patient_id, app_date)
        );
        """
        async with self.pool.acquire() as conn:
            await conn.execute(ddl)
            logger.info("Database schema initialized successfully.")

db = Database()
