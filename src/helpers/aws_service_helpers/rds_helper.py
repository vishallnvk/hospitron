"""
RDS Helper for Hospital Management System
Provides database connection and query execution utilities for RDS instances.
"""

import os
import logging
import pymysql
import psycopg2
import psycopg2.extras
from typing import Optional, List, Dict, Any, Tuple, Union
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
import json

from helpers.common_helper.logger_helper import LoggerHelper
from helpers.common_helper.database_operation_wrapper import database_operation_wrapper


@dataclass
class DatabaseConfig:
    """Database configuration settings"""
    host: str
    port: int
    database: str
    username: str
    password: str
    engine: str  # 'mysql' or 'postgresql'
    
    @classmethod
    def from_environment(cls, prefix: str = "DB") -> 'DatabaseConfig':
        """Create config from environment variables"""
        return cls(
            host=os.getenv(f"{prefix}_HOST", "localhost"),
            port=int(os.getenv(f"{prefix}_PORT", "3306" if os.getenv(f"{prefix}_ENGINE", "mysql") == "mysql" else "5432")),
            database=os.getenv(f"{prefix}_NAME", "hospitron"),
            username=os.getenv(f"{prefix}_USER", "admin"),
            password=os.getenv(f"{prefix}_PASSWORD", ""),
            engine=os.getenv(f"{prefix}_ENGINE", "mysql")
        )


class RDSConnectionError(Exception):
    """Custom exception for RDS connection issues"""
    pass


class RDSQueryError(Exception):
    """Custom exception for RDS query issues"""
    pass


class RDSHelper:
    """
    Helper class for RDS database operations.
    Supports both MySQL and PostgreSQL engines.
    """
    
    def __init__(self, config: Optional[DatabaseConfig] = None):
        """
        Initialize RDS helper with database configuration
        
        Args:
            config: Database configuration. If None, loads from environment variables
        """
        self.config = config or DatabaseConfig.from_environment()
        self.logger = LoggerHelper.get_logger(__name__)
        self._connection = None
        
        # Validate configuration
        if not all([self.config.host, self.config.database, self.config.username]):
            raise ValueError("Database host, database name, and username are required")
        
        if self.config.engine not in ['mysql', 'postgresql']:
            raise ValueError("Database engine must be 'mysql' or 'postgresql'")
    
    def _get_connection_params(self) -> Dict[str, Any]:
        """Get connection parameters based on database engine"""
        base_params = {
            'host': self.config.host,
            'port': self.config.port,
            'user': self.config.username,
            'password': self.config.password,
            'database': self.config.database
        }
        
        if self.config.engine == 'mysql':
            return {
                **base_params,
                'charset': 'utf8mb4',
                'autocommit': False,
                'connect_timeout': 10,
                'read_timeout': 30,
                'write_timeout': 30
            }
        else:  # postgresql
            return {
                **base_params,
                'connect_timeout': 10,
                'options': '-c statement_timeout=30000'
            }
    
    @contextmanager
    def get_connection(self):
        """
        Context manager for database connections
        
        Yields:
            Database connection object
            
        Raises:
            RDSConnectionError: If connection fails
        """
        connection = None
        try:
            params = self._get_connection_params()
            
            if self.config.engine == 'mysql':
                connection = pymysql.connect(**params)
            else:  # postgresql
                connection = psycopg2.connect(**params)
            
            self.logger.info(f"Connected to {self.config.engine} database: {self.config.host}:{self.config.port}/{self.config.database}")
            yield connection
            
        except (pymysql.Error, psycopg2.Error) as e:
            self.logger.error(f"Database connection error: {str(e)}")
            raise RDSConnectionError(f"Failed to connect to database: {str(e)}")
        except Exception as e:
            self.logger.error(f"Unexpected connection error: {str(e)}")
            raise RDSConnectionError(f"Unexpected connection error: {str(e)}")
        finally:
            if connection:
                try:
                    connection.close()
                    self.logger.debug("Database connection closed")
                except Exception as e:
                    self.logger.warning(f"Error closing connection: {str(e)}")
    
    @database_operation_wrapper
    def execute_query(self, query: str, params: Optional[Tuple] = None, fetch_results: bool = True) -> Optional[List[Dict[str, Any]]]:
        """
        Execute a SQL query
        
        Args:
            query: SQL query string
            params: Query parameters tuple
            fetch_results: Whether to fetch and return results
            
        Returns:
            Query results as list of dictionaries, or None for non-select queries
            
        Raises:
            RDSQueryError: If query execution fails
        """
        try:
            with self.get_connection() as connection:
                with connection.cursor() as cursor:
                    # Configure cursor to return results as dictionaries
                    if self.config.engine == 'mysql':
                        cursor = connection.cursor(pymysql.cursors.DictCursor)
                    else:  # postgresql
                        cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
                    
                    self.logger.debug(f"Executing query: {query[:100]}{'...' if len(query) > 100 else ''}")
                    
                    # Execute query with parameters
                    cursor.execute(query, params or ())
                    
                    results = None
                    if fetch_results:
                        results = cursor.fetchall()
                        # Convert to list of dictionaries for consistency
                        if results:
                            results = [dict(row) for row in results]
                        self.logger.debug(f"Query returned {len(results) if results else 0} rows")
                    else:
                        # For non-select queries, return affected row count
                        affected_rows = cursor.rowcount
                        self.logger.debug(f"Query affected {affected_rows} rows")
                        results = [{"affected_rows": affected_rows}]
                    
                    # Commit the transaction
                    connection.commit()
                    return results
                    
        except (pymysql.Error, psycopg2.Error) as e:
            self.logger.error(f"Query execution error: {str(e)}")
            raise RDSQueryError(f"Query execution failed: {str(e)}")
        except Exception as e:
            self.logger.error(f"Unexpected query error: {str(e)}")
            raise RDSQueryError(f"Unexpected query error: {str(e)}")
    
    @database_operation_wrapper
    def execute_transaction(self, queries: List[Tuple[str, Optional[Tuple]]]) -> bool:
        """
        Execute multiple queries in a transaction
        
        Args:
            queries: List of (query, params) tuples
            
        Returns:
            True if transaction successful
            
        Raises:
            RDSQueryError: If transaction fails
        """
        try:
            with self.get_connection() as connection:
                with connection.cursor() as cursor:
                    try:
                        # Begin transaction
                        connection.autocommit = False
                        
                        for query, params in queries:
                            self.logger.debug(f"Executing transaction query: {query[:50]}{'...' if len(query) > 50 else ''}")
                            cursor.execute(query, params or ())
                        
                        # Commit transaction
                        connection.commit()
                        self.logger.info(f"Transaction completed successfully with {len(queries)} queries")
                        return True
                        
                    except Exception as e:
                        # Rollback on error
                        connection.rollback()
                        self.logger.error(f"Transaction rolled back due to error: {str(e)}")
                        raise
                        
        except (pymysql.Error, psycopg2.Error) as e:
            raise RDSQueryError(f"Transaction failed: {str(e)}")
        except Exception as e:
            raise RDSQueryError(f"Unexpected transaction error: {str(e)}")
    
    @database_operation_wrapper
    def get_paginated_results(self, base_query: str, params: Optional[Tuple] = None, 
                             page: int = 1, page_size: int = 20, order_by: str = "id") -> Dict[str, Any]:
        """
        Execute a paginated query
        
        Args:
            base_query: Base SQL query without LIMIT/OFFSET
            params: Query parameters
            page: Page number (1-based)
            page_size: Number of items per page
            order_by: Column to order by
            
        Returns:
            Dictionary with pagination information and results
        """
        if page < 1:
            page = 1
        if page_size < 1 or page_size > 100:
            page_size = 20
        
        offset = (page - 1) * page_size
        
        # Add ordering and pagination to query
        if self.config.engine == 'mysql':
            paginated_query = f"{base_query} ORDER BY {order_by} LIMIT {page_size} OFFSET {offset}"
        else:  # postgresql
            paginated_query = f"{base_query} ORDER BY {order_by} LIMIT {page_size} OFFSET {offset}"
        
        # Get total count
        count_query = f"SELECT COUNT(*) as total FROM ({base_query}) as count_query"
        
        try:
            # Execute count query
            count_result = self.execute_query(count_query, params)
            total_count = count_result[0]['total'] if count_result else 0
            
            # Execute paginated query
            results = self.execute_query(paginated_query, params)
            
            total_pages = (total_count + page_size - 1) // page_size
            
            return {
                'data': results or [],
                'pagination': {
                    'current_page': page,
                    'page_size': page_size,
                    'total_count': total_count,
                    'total_pages': total_pages,
                    'has_next': page < total_pages,
                    'has_previous': page > 1
                }
            }
            
        except Exception as e:
            self.logger.error(f"Paginated query error: {str(e)}")
            raise RDSQueryError(f"Paginated query failed: {str(e)}")
    
    @database_operation_wrapper
    def bulk_insert(self, table_name: str, data: List[Dict[str, Any]], 
                   batch_size: int = 100, on_conflict: str = "ignore") -> int:
        """
        Bulk insert data into a table
        
        Args:
            table_name: Target table name
            data: List of dictionaries with column data
            batch_size: Number of rows per batch
            on_conflict: How to handle conflicts ('ignore', 'update', 'error')
            
        Returns:
            Total number of rows inserted
        """
        if not data:
            return 0
        
        total_inserted = 0
        
        try:
            # Get column names from first record
            columns = list(data[0].keys())
            column_names = ', '.join(columns)
            
            # Process data in batches
            for i in range(0, len(data), batch_size):
                batch = data[i:i + batch_size]
                
                # Build values placeholder
                if self.config.engine == 'mysql':
                    placeholders = ', '.join(['%s'] * len(columns))
                    values_placeholder = ', '.join([f"({placeholders})"] * len(batch))
                    
                    # Build conflict resolution
                    if on_conflict == 'ignore':
                        conflict_clause = "ON DUPLICATE KEY UPDATE id=id"
                    elif on_conflict == 'update':
                        updates = ', '.join([f"{col}=VALUES({col})" for col in columns if col != 'id'])
                        conflict_clause = f"ON DUPLICATE KEY UPDATE {updates}"
                    else:
                        conflict_clause = ""
                else:  # postgresql
                    placeholders = ', '.join(['%s'] * len(columns))
                    values_placeholder = ', '.join([f"({placeholders})"] * len(batch))
                    
                    if on_conflict == 'ignore':
                        conflict_clause = "ON CONFLICT DO NOTHING"
                    elif on_conflict == 'update':
                        updates = ', '.join([f"{col}=EXCLUDED.{col}" for col in columns if col != 'id'])
                        conflict_clause = f"ON CONFLICT (id) DO UPDATE SET {updates}"
                    else:
                        conflict_clause = ""
                
                # Build query
                query = f"INSERT INTO {table_name} ({column_names}) VALUES {values_placeholder}"
                if conflict_clause:
                    query += f" {conflict_clause}"
                
                # Flatten batch data for parameters
                params = []
                for row in batch:
                    params.extend([row[col] for col in columns])
                
                # Execute batch
                result = self.execute_query(query, tuple(params), fetch_results=False)
                batch_inserted = result[0]['affected_rows'] if result else 0
                total_inserted += batch_inserted
                
                self.logger.debug(f"Inserted {batch_inserted} rows in batch {i // batch_size + 1}")
            
            self.logger.info(f"Bulk insert completed: {total_inserted} rows inserted into {table_name}")
            return total_inserted
            
        except Exception as e:
            self.logger.error(f"Bulk insert error: {str(e)}")
            raise RDSQueryError(f"Bulk insert failed: {str(e)}")
    
    @database_operation_wrapper
    def table_exists(self, table_name: str) -> bool:
        """
        Check if a table exists in the database
        
        Args:
            table_name: Name of the table to check
            
        Returns:
            True if table exists, False otherwise
        """
        try:
            if self.config.engine == 'mysql':
                query = """
                SELECT COUNT(*) as count 
                FROM information_schema.tables 
                WHERE table_schema = %s AND table_name = %s
                """
                params = (self.config.database, table_name)
            else:  # postgresql
                query = """
                SELECT COUNT(*) as count 
                FROM information_schema.tables 
                WHERE table_catalog = %s AND table_name = %s
                """
                params = (self.config.database, table_name)
            
            result = self.execute_query(query, params)
            return result[0]['count'] > 0 if result else False
            
        except Exception as e:
            self.logger.error(f"Table existence check error: {str(e)}")
            return False
    
    @database_operation_wrapper
    def get_table_schema(self, table_name: str) -> List[Dict[str, Any]]:
        """
        Get table schema information
        
        Args:
            table_name: Name of the table
            
        Returns:
            List of column information dictionaries
        """
        try:
            if self.config.engine == 'mysql':
                query = """
                SELECT column_name, data_type, is_nullable, column_default, column_key
                FROM information_schema.columns 
                WHERE table_schema = %s AND table_name = %s
                ORDER BY ordinal_position
                """
                params = (self.config.database, table_name)
            else:  # postgresql
                query = """
                SELECT column_name, data_type, is_nullable, column_default, 
                       CASE WHEN constraint_type = 'PRIMARY KEY' THEN 'PRI' ELSE '' END as column_key
                FROM information_schema.columns c
                LEFT JOIN information_schema.key_column_usage kcu ON c.column_name = kcu.column_name
                LEFT JOIN information_schema.table_constraints tc ON kcu.constraint_name = tc.constraint_name
                WHERE c.table_catalog = %s AND c.table_name = %s
                ORDER BY c.ordinal_position
                """
                params = (self.config.database, table_name)
            
            return self.execute_query(query, params) or []
            
        except Exception as e:
            self.logger.error(f"Schema retrieval error: {str(e)}")
            raise RDSQueryError(f"Failed to get table schema: {str(e)}")
    
    def test_connection(self) -> bool:
        """
        Test database connectivity
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            with self.get_connection() as connection:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT 1")
                    result = cursor.fetchone()
                    
            self.logger.info("Database connection test successful")
            return True
            
        except Exception as e:
            self.logger.error(f"Database connection test failed: {str(e)}")
            return False
    
    def get_database_info(self) -> Dict[str, str]:
        """
        Get database information
        
        Returns:
            Dictionary with database information
        """
        try:
            if self.config.engine == 'mysql':
                version_query = "SELECT VERSION() as version"
            else:  # postgresql
                version_query = "SELECT version() as version"
            
            result = self.execute_query(version_query)
            version = result[0]['version'] if result else 'Unknown'
            
            return {
                'engine': self.config.engine,
                'host': self.config.host,
                'port': str(self.config.port),
                'database': self.config.database,
                'version': version
            }
            
        except Exception as e:
            self.logger.error(f"Database info retrieval error: {str(e)}")
            return {
                'engine': self.config.engine,
                'host': self.config.host,
                'port': str(self.config.port),
                'database': self.config.database,
                'version': 'Unknown',
                'error': str(e)
            }
