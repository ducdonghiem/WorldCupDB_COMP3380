"""
Main application module for the FIFA World Cup Database Query System.

This module provides the main application class that orchestrates all components.
"""

import sys
import time
from typing import Optional

from .db import DatabaseConnection
from .display import Display
from .queries import QueryManager
from .db_manager import DatabaseManager
from .config import DB_CONFIG


class WorldCupApp:
    """Main application class for the FIFA World Cup Database Query System."""
    
    def __init__(self):
        """Initialize the application."""
        self.db = DatabaseConnection()
        self.query_manager = None
        self.db_manager = None
        self.running = True
    
    def connect_to_database(self) -> bool:
        """Attempt to connect to the database."""
        if not DB_CONFIG['user'] or not DB_CONFIG['password']:
            Display.print_error("Database credentials not configured!")
            print("\nPlease edit interface/config.py and set your username and password.")
            return False
        
        print(f"Connecting to {DB_CONFIG['server']}...")
        if self.db.connect():
            Display.print_success("Connected to database successfully!")
            self.query_manager = QueryManager(self.db)
            self.db_manager = DatabaseManager(self.db)
            return True
        else:
            Display.print_error("Failed to connect to database.")
            return False
    
    def run(self):
        """Run the main application loop."""
        Display.clear_screen()
        
        if not self.connect_to_database():
            Display.wait_for_enter()
            return
        
        Display.wait_for_enter("\nPress [Enter] to continue to main menu...")
        
        while self.running:
            self.show_main_menu()
    
    def show_main_menu(self):
        """Display and handle the main menu."""
        Display.clear_screen()
        Display.print_menu("FIFA WORLD CUP DATABASE QUERY SYSTEM", [
            ('1', 'Run predefined queries'),
            ('2', 'View database tables (sample data)'),
            ('3', 'Database management (reset/repopulate)'),
            ('4', 'Help menu'),
            ('5', 'Quit application')
        ])
        
        choice = Display.get_input()
        
        if choice == '1':
            self.show_queries_menu()
        elif choice == '2':
            self.show_tables_menu()
        elif choice == '3':
            self.show_management_menu()
        elif choice == '4':
            self.show_help_menu()
        elif choice == '5' or choice.lower() == 'q':
            self.quit_application()
        else:
            Display.print_error("Invalid selection. Please try again.")
            Display.wait_for_enter()
    
    def show_queries_menu(self):
        """Display and handle the predefined queries menu."""
        while True:
            Display.clear_screen()
            
            # Build menu options from query list
            queries = self.query_manager.get_query_list()
            options = [(key, desc) for key, name, desc in queries]
            options.append(('b', 'Back to main menu'))
            options.append(('q', 'Quit application'))
            
            Display.print_menu("PREDEFINED QUERIES", options)
            
            choice = Display.get_input("> Enter query number: ")
            
            if choice.lower() == 'b' or choice.lower() == 'm':
                return
            elif choice.lower() == 'q':
                self.quit_application()
                return
            elif choice in [q[0] for q in queries]:
                result = self.execute_query(choice)
                if result == 'q':
                    self.quit_application()
                    return
                elif result == 'm':
                    return
                # 'b' or None continues the loop (back to query selection)
            else:
                Display.print_error("Invalid selection. Please try again.")
                Display.wait_for_enter()
    
    def execute_query(self, query_key: str) -> Optional[str]:
        """Execute a predefined query and display results."""
        query_def = self.query_manager.get_query(query_key)
        if not query_def:
            Display.print_error("Query not found.")
            Display.wait_for_enter()
            return None
        
        params = {}
        
        # Collect parameters if needed
        if self.query_manager.query_requires_params(query_key):
            Display.clear_screen()
            print(f"\nQuery: {query_def['name']}")
            print("-" * 40)
            
            for param_def in query_def.get('params', []):
                while True:
                    value = Display.get_input(param_def['prompt'])
                    
                    if value.lower() == 'b':
                        return None
                    
                    valid, converted, error = self.query_manager.validate_param(value, param_def)
                    if valid:
                        params[param_def['name']] = converted
                        break
                    else:
                        Display.print_error(error)
        
        # Execute query
        Display.clear_screen()
        print(f"\nExecuting: {query_def['name']}...")
        
        try:
            start_time = time.time()
            rows, columns, sort_info = self.query_manager.execute_query(query_key, params)
            exec_time = time.time() - start_time
            
            return Display.print_paginated_results(
                rows, columns, 
                query_def['name'], 
                exec_time,
                sort_info
            )
            # Returns 'b' for back to queries, 'm' for main menu, 'q' for quit
        except Exception as e:
            Display.print_error(f"Query failed: {e}")
            Display.wait_for_enter()
            return None
    
    def show_tables_menu(self):
        """Display and handle the table viewing menu."""
        while True:
            Display.clear_screen()
            
            try:
                tables = self.db.get_table_names()
            except Exception as e:
                Display.print_error(f"Could not retrieve tables: {e}")
                Display.wait_for_enter()
                return
            
            # Build menu
            options = [(str(i + 1), table) for i, table in enumerate(tables)]
            options.append(('b', 'Back to main menu'))
            
            Display.print_menu("VIEW DATABASE TABLES", options)
            
            choice = Display.get_input("> Enter table number: ")
            
            if choice.lower() == 'b' or choice.lower() == 'm':
                return
            elif choice.lower() == 'q':
                self.quit_application()
                return
            
            try:
                idx = int(choice) - 1
                if 0 <= idx < len(tables):
                    result = self.view_table(tables[idx])
                    if result == 'q':
                        self.quit_application()
                        return
                    elif result == 'm':
                        return
                    # 'b' or None continues the loop (back to table selection)
                else:
                    Display.print_error("Invalid selection.")
                    Display.wait_for_enter()
            except ValueError:
                Display.print_error("Please enter a valid number.")
                Display.wait_for_enter()
    
    def view_table(self, table_name: str):
        """View data from a table with pagination."""
        try:
            # Get total count first
            total_count = self.db.get_table_row_count(table_name)
            
            if total_count == 0:
                Display.clear_screen()
                print(f"\nTable: {table_name}")
                print("-" * 40)
                print("Table is empty.")
                Display.wait_for_enter()
                return None
            
            # Get all data for pagination
            rows, columns = self.db.get_table_data(table_name)
            
            # Use the same pagination as queries
            result = Display.print_paginated_results(
                rows, columns,
                f"Table: {table_name}",
                sort_info=f"Total rows: {total_count}"
            )
            
            return result  # 'b' for back to tables, 'm' for main menu, 'q' for quit
            
        except Exception as e:
            Display.print_error(f"Could not read table: {e}")
            Display.wait_for_enter()
            return None
    
    def show_management_menu(self):
        """Display and handle the database management menu."""
        while True:
            Display.clear_screen()
            Display.print_menu("DATABASE MANAGEMENT", [
                ('1', 'View database statistics'),
                ('2', 'Delete all data (clear tables)'),
                ('3', 'Repopulate database (load from CSV files)'),
                ('4', 'Reset database (delete + repopulate)'),
                ('b', 'Back to main menu')
            ])
            
            print("\n⚠  WARNING: Options 2-4 affect the entire database!")
            
            choice = Display.get_input()
            
            if choice == '1':
                self.show_database_stats()
            elif choice == '2':
                self.delete_all_data()
            elif choice == '3':
                self.repopulate_database()
            elif choice == '4':
                self.reset_database()
            elif choice.lower() == 'b' or choice.lower() == 'm':
                return
            elif choice.lower() == 'q':
                self.quit_application()
                return
    
    def show_database_stats(self):
        """Display database statistics."""
        Display.clear_screen()
        print("\nDatabase Statistics")
        print("-" * 40)
        
        try:
            stats = self.db_manager.get_database_stats()
            total = 0
            for table, count in stats:
                status = str(count) if count >= 0 else "ERROR"
                print(f"  {table}: {status} rows")
                if count > 0:
                    total += count
            print("-" * 40)
            print(f"  TOTAL: {total} rows")
        except Exception as e:
            Display.print_error(f"Could not retrieve stats: {e}")
        
        Display.wait_for_enter()
    
    def delete_all_data(self):
        """Delete all data from the database."""
        Display.clear_screen()
        print("\n⚠  DELETE ALL DATA")
        print("-" * 40)
        print("This will DELETE all data from all tables.")
        print("This action CANNOT be undone.\n")
        
        if not Display.confirm("Are you sure?", require_yes=True):
            print("\nOperation cancelled.")
            Display.wait_for_enter()
            return
        
        print("\nDeleting data...")
        
        def progress(msg, current, total):
            print(f"  [{current}/{total}] {msg}")
        
        success, message = self.db_manager.delete_all_data(progress)
        
        if success:
            Display.print_success(message)
        else:
            Display.print_error(message)
        
        Display.wait_for_enter()
    
    def repopulate_database(self):
        """Repopulate the database from CSV files."""
        Display.clear_screen()
        print("\n⚠  REPOPULATE DATABASE")
        print("-" * 40)
        print("This will load data from CSV files into the database.")
        print("Existing data may cause conflicts.\n")
        
        if not Display.confirm("Continue?"):
            print("\nOperation cancelled.")
            Display.wait_for_enter()
            return
        
        print("\nRepopulating database...")
        
        def progress(msg):
            print(f"  {msg}")
        
        success, message, row_counts = self.db_manager.repopulate_database(progress)
        
        if success:
            Display.print_success(message)
            print("\nRows loaded per table:")
            for table, count in row_counts.items():
                print(f"  {table}: {count}")
        else:
            Display.print_error(message)
        
        Display.wait_for_enter()
    
    def reset_database(self):
        """Reset the database (delete all then repopulate)."""
        Display.clear_screen()
        print("\n⚠  RESET DATABASE")
        print("-" * 40)
        print("This will:")
        print("  1. DELETE all existing data")
        print("  2. REPOPULATE from CSV files")
        print("\nThis action CANNOT be undone.\n")
        
        if not Display.confirm("Are you sure?", require_yes=True):
            print("\nOperation cancelled.")
            Display.wait_for_enter()
            return
        
        print("\nResetting database...")
        start_time = time.time()
        
        def progress(msg):
            print(f"  {msg}")
        
        success, message = self.db_manager.reset_database(progress)
        elapsed = time.time() - start_time
        
        if success:
            Display.print_success(f"{message} ({elapsed:.1f}s)")
        else:
            Display.print_error(message)
        
        Display.wait_for_enter()
    
    def show_help_menu(self):
        """Display the help menu."""
        Display.clear_screen()
        Display.print_header("HELP MENU - INSTRUCTIONS FOR USE")
        
        print("""
NAVIGATION:
  - Enter numbers or letters as shown in brackets [1], [b], etc.
  - Press Enter to confirm your selection
  - Type [q] at any time to quit the application
  - Type [b] or [m] to go back or return to main menu

AVAILABLE QUERIES:
  Predefined analytical queries covering:
  - Tournament statistics and winners
  - Player performance metrics (goals, cards, appearances)
  - Team statistics
  - Match records and highlights
  - Referee and manager data
  
  All queries use pagination (10 results per page)
  Some queries require input parameters (e.g., tournament year)

VIEWING DATA:
  - Results displayed in formatted ASCII tables
  - Column headers clearly label all data
  - Results ordered logically (by ranking, date, etc.)
  - Use [n]/[p] to navigate between pages
  - Use [e] to export full results to CSV file
  - Use [a] to show all results (may be long!)

DATABASE MANAGEMENT:
  - Option [3] from main menu
  - View statistics: Shows row counts for all tables
  - Delete all data: Clears all tables
  - Repopulate: Loads data from CSV files in ./csv directory
  - Reset: Combines delete + repopulate
  - Requires typing 'YES' for destructive operations

SECURITY NOTE:
  - Direct SQL input is NOT allowed
  - All queries use parameterized statements
  - User inputs are validated and sanitized
""")
        
        Display.wait_for_enter("\nPress [Enter] to return to main menu...")
    
    def quit_application(self):
        """Clean up and quit the application."""
        self.running = False
        if self.db:
            self.db.disconnect()
        print("\nGoodbye!")
        sys.exit(0)