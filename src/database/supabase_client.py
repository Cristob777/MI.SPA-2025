"""Supabase database client"""
import os
from typing import Dict, List, Any, Optional
from supabase import create_client, Client
from dotenv import load_dotenv

from src.utils.logger import setup_logger

logger = setup_logger(__name__)

load_dotenv()

class SupabaseClient:
    """Client for interacting with Supabase database"""

    def __init__(
        self,
        url: Optional[str] = None,
        key: Optional[str] = None
    ):
        """
        Initialize Supabase client

        Args:
            url: Supabase project URL (defaults to env var)
            key: Supabase anon/service key (defaults to env var)
        """
        self.url = url or os.getenv("SUPABASE_URL")
        self.key = key or os.getenv("SUPABASE_SERVICE_KEY") or os.getenv("SUPABASE_ANON_KEY")

        if not self.url or not self.key:
            raise ValueError("SUPABASE_URL and SUPABASE_SERVICE_KEY must be set")

        self.client: Client = create_client(self.url, self.key)
        logger.info(f"Connected to Supabase: {self.url}")

    def insert_records(
        self,
        table: str,
        records: List[Dict[str, Any]],
        batch_size: int = 1000
    ) -> int:
        """
        Insert records in batches

        Args:
            table: Table name
            records: List of records to insert
            batch_size: Number of records per batch

        Returns:
            Number of records inserted
        """
        if not records:
            logger.warning(f"No records to insert into {table}")
            return 0

        total_inserted = 0

        for i in range(0, len(records), batch_size):
            batch = records[i:i + batch_size]

            try:
                response = self.client.table(table).insert(batch).execute()
                total_inserted += len(batch)
                logger.debug(f"Inserted {len(batch)} records into {table}")

            except Exception as e:
                logger.error(f"Failed to insert batch into {table}: {e}")
                raise

        logger.info(f"Successfully inserted {total_inserted} records into {table}")
        return total_inserted

    def upsert_records(
        self,
        table: str,
        records: List[Dict[str, Any]],
        on_conflict: str = "id"
    ) -> int:
        """
        Upsert records (insert or update on conflict)

        Args:
            table: Table name
            records: List of records to upsert
            on_conflict: Column(s) to check for conflicts

        Returns:
            Number of records upserted
        """
        if not records:
            return 0

        try:
            response = self.client.table(table).upsert(records).execute()
            logger.info(f"Upserted {len(records)} records into {table}")
            return len(records)

        except Exception as e:
            logger.error(f"Failed to upsert into {table}: {e}")
            raise

    def query(
        self,
        table: str,
        select: str = "*",
        filters: Optional[Dict[str, Any]] = None,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Query records from a table

        Args:
            table: Table name
            select: Columns to select
            filters: Dict of column: value filters
            limit: Maximum number of records to return

        Returns:
            List of records
        """
        query = self.client.table(table).select(select)

        if filters:
            for column, value in filters.items():
                query = query.eq(column, value)

        if limit:
            query = query.limit(limit)

        try:
            response = query.execute()
            return response.data

        except Exception as e:
            logger.error(f"Query failed on {table}: {e}")
            raise

    def execute_sql(self, sql: str) -> Any:
        """
        Execute raw SQL query

        Args:
            sql: SQL query string

        Returns:
            Query results
        """
        try:
            response = self.client.rpc("exec_sql", {"query": sql}).execute()
            return response.data

        except Exception as e:
            logger.error(f"SQL execution failed: {e}")
            raise

    def get_batch_info(self, batch_id: str) -> Optional[Dict[str, Any]]:
        """Get metadata for a specific batch"""
        try:
            response = self.client.table("extraction_metadata") \
                .select("*") \
                .eq("batch_id", batch_id) \
                .execute()

            if response.data:
                return response.data[0]
            return None

        except Exception as e:
            logger.error(f"Failed to get batch info: {e}")
            return None

    def get_latest_batch(self) -> Optional[Dict[str, Any]]:
        """Get the most recent extraction batch"""
        try:
            response = self.client.table("extraction_metadata") \
                .select("*") \
                .order("extraction_timestamp", desc=True) \
                .limit(1) \
                .execute()

            if response.data:
                return response.data[0]
            return None

        except Exception as e:
            logger.error(f"Failed to get latest batch: {e}")
            return None

# Singleton instance
_client: Optional[SupabaseClient] = None

def get_supabase_client() -> SupabaseClient:
    """Get or create Supabase client singleton"""
    global _client
    if _client is None:
        _client = SupabaseClient()
    return _client
