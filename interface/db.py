"""
Database connection module for the FIFA World Cup Database Query System.

Handles all database connectivity and provides methods for executing queries safely.
"""

import pymssql
from typing import List, Tuple, Optional, Any
from .config import DB_CONFIG


class DatabaseConnection:
    """Manages database connections and query execution."""
    
    def __init__(self):
        """Initialize the database connection manager."""
        self.connection = None
        self.cursor = None
    
    def connect(self) -> bool:
        """
        Establish a connection to the database.
        
        Returns:
            bool: True if connection successful, False otherwise.
        """
        try:
            self.connection = pymssql.connect(
                server=DB_CONFIG['server'],
                database=DB_CONFIG['database'],
                user=DB_CONFIG['user'],
                password=DB_CONFIG['password']
            )
            self.cursor = self.connection.cursor()
            return True
        except Exception as e:
            print(f"Database connection error: {e}")
            return False
    
    def disconnect(self):
        """Close the database connection."""
        if self.cursor:
            self.cursor.close()
        if self.connection:
            self.connection.close()
        self.cursor = None
        self.connection = None
    
    def is_connected(self) -> bool:
        """Check if database connection is active."""
        return self.connection is not None and self.cursor is not None
    
    def execute_query(self, query: str, params: Tuple = None) -> Tuple[List[Tuple], List[str]]:
        """
        Execute a SELECT query and return results.
        
        Args:
            query: SQL query string (parameterized)
            params: Optional tuple of parameters for the query
            
        Returns:
            Tuple of (rows, column_names)
        """
        if not self.is_connected():
            raise ConnectionError("Not connected to database")
        
        try:
            if params:
                self.cursor.execute(query, params)
            else:
                self.cursor.execute(query)
            
            rows = self.cursor.fetchall()
            columns = [desc[0] for desc in self.cursor.description] if self.cursor.description else []
            return rows, columns
        except Exception as e:
            raise Exception(f"Query execution error: {e}")
    
    def execute_non_query(self, query: str, params: Tuple = None) -> int:
        """
        Execute a non-SELECT query (INSERT, UPDATE, DELETE, etc.)
        
        Args:
            query: SQL query string (parameterized)
            params: Optional tuple of parameters for the query
            
        Returns:
            Number of rows affected
        """
        if not self.is_connected():
            raise ConnectionError("Not connected to database")
        
        try:
            if params:
                self.cursor.execute(query, params)
            else:
                self.cursor.execute(query)
            
            self.connection.commit()
            return self.cursor.rowcount
        except Exception as e:
            self.connection.rollback()
            raise Exception(f"Query execution error: {e}")
    
    def execute_many(self, query: str, data: List[Tuple], batch_size: int = 1000) -> int:
        """
        Execute a query with multiple parameter sets (for bulk inserts).
        
        Args:
            query: SQL query string with parameter placeholders
            data: List of tuples containing parameter values
            batch_size: Number of records per batch
            
        Returns:
            Total number of rows affected
        """
        if not self.is_connected():
            raise ConnectionError("Not connected to database")
        
        total_rows = 0
        try:
            for i in range(0, len(data), batch_size):
                batch = data[i:i + batch_size]
                self.cursor.executemany(query, batch)
                total_rows += len(batch)
            
            self.connection.commit()
            return total_rows
        except Exception as e:
            self.connection.rollback()
            raise Exception(f"Bulk insert error: {e}")
    
    def get_table_row_count(self, table_name: str) -> int:
        """
        Get the row count for a specific table.
        
        Args:
            table_name: Name of the table
            
        Returns:
            Number of rows in the table
        """
        # Validate table name to prevent SQL injection
        valid_tables = self.get_table_names()
        if table_name.upper() not in [t.upper() for t in valid_tables]:
            raise ValueError(f"Invalid table name: {table_name}")
        
        rows, _ = self.execute_query(f"SELECT COUNT(*) FROM {table_name}")
        return rows[0][0] if rows else 0
    
    def get_table_names(self) -> List[str]:
        """
        Get list of all tables in the database.
        
        Returns:
            List of table names
        """
        query = """
            SELECT TABLE_NAME 
            FROM INFORMATION_SCHEMA.TABLES 
            WHERE TABLE_TYPE = 'BASE TABLE'
            ORDER BY TABLE_NAME
        """
        rows, _ = self.execute_query(query)
        return [row[0] for row in rows]
    
    def get_table_sample(self, table_name: str, limit: int = 10) -> Tuple[List[Tuple], List[str]]:
        """
        Get a sample of rows from a table.
        
        Args:
            table_name: Name of the table
            limit: Maximum number of rows to return
            
        Returns:
            Tuple of (rows, column_names)
        """
        # Validate table name to prevent SQL injection
        valid_tables = self.get_table_names()
        if table_name.upper() not in [t.upper() for t in valid_tables]:
            raise ValueError(f"Invalid table name: {table_name}")
        
        query = f"SELECT TOP {int(limit)} * FROM {table_name}"
        return self.execute_query(query)
    
    def get_table_data(self, table_name: str) -> Tuple[List[Tuple], List[str]]:
        """
        Get all rows from a table.
        
        Args:
            table_name: Name of the table
            
        Returns:
            Tuple of (rows, column_names)
        """
        # Validate table name to prevent SQL injection
        valid_tables = self.get_table_names()
        if table_name.upper() not in [t.upper() for t in valid_tables]:
            raise ValueError(f"Invalid table name: {table_name}")
        
        query = f"SELECT * FROM {table_name}"
        return self.execute_query(query)
    
    def table_exists(self, table_name: str) -> bool:
        """Check if a table exists in the database."""
        query = """
            SELECT COUNT(*) 
            FROM INFORMATION_SCHEMA.TABLES 
            WHERE TABLE_NAME = %s
        """
        rows, _ = self.execute_query(query, (table_name,))
        return rows[0][0] > 0 if rows else False