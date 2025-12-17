"""
Display module for the FIFA World Cup Database Query System.

Handles all output formatting, ASCII tables, and user interface elements.
"""

import os
import csv
from typing import List, Tuple, Optional, Any
from datetime import datetime
from .config import ROWS_PER_PAGE, MAX_COLUMN_WIDTH, EXPORT_DIRECTORY


class Display:
    """Handles all display and formatting operations."""
    
    HEADER_WIDTH = 60
    
    @staticmethod
    def clear_screen():
        """Clear the terminal screen."""
        os.system('cls' if os.name == 'nt' else 'clear')
    
    @staticmethod
    def print_header(title: str):
        """Print a formatted header box."""
        print("+" + "=" * (Display.HEADER_WIDTH - 2) + "+")
        print("|" + title.center(Display.HEADER_WIDTH - 2) + "|")
        print("+" + "=" * (Display.HEADER_WIDTH - 2) + "+")
    
    @staticmethod
    def print_subheader(title: str):
        """Print a formatted subheader."""
        print("-" * Display.HEADER_WIDTH)
        print(title)
        print("-" * Display.HEADER_WIDTH)
    
    @staticmethod
    def print_separator():
        """Print a separator line."""
        print("-" * Display.HEADER_WIDTH)
    
    @staticmethod
    def print_menu(title: str, options: List[Tuple[str, str]]):
        """
        Print a formatted menu.
        
        Args:
            title: Menu title
            options: List of (key, description) tuples
        """
        Display.print_header(title)
        print()
        for key, description in options:
            print(f"  [{key}] {description}")
        print()
        Display.print_separator()
    
    @staticmethod
    def get_input(prompt: str = "> Enter selection: ") -> str:
        """Get user input with prompt."""
        return input(prompt).strip()
    
    @staticmethod
    def wait_for_enter(message: str = "Press [Enter] to continue..."):
        """Wait for user to press Enter."""
        input(message)
    
    @staticmethod
    def confirm(message: str, require_yes: bool = False) -> bool:
        """
        Get confirmation from user.
        
        Args:
            message: Confirmation message
            require_yes: If True, user must type 'YES' to confirm
            
        Returns:
            True if confirmed, False otherwise
        """
        if require_yes:
            response = input(f"{message} Type 'YES' to confirm: ").strip()
            return response == 'YES'
        else:
            response = input(f"{message} (y/n): ").strip().lower()
            return response in ('y', 'yes')
    
    @staticmethod
    def truncate_value(value: Any, max_width: int = MAX_COLUMN_WIDTH) -> str:
        """Truncate a value to fit within max width."""
        str_value = str(value) if value is not None else ""
        if len(str_value) > max_width:
            return str_value[:max_width - 3] + "..."
        return str_value
    
    @staticmethod
    def format_table(rows: List[Tuple], columns: List[str], 
                     show_row_numbers: bool = True) -> List[str]:
        """
        Format data as an ASCII table.
        
        Args:
            rows: List of data rows
            columns: List of column names
            show_row_numbers: Whether to show row numbers
            
        Returns:
            List of formatted lines
        """
        if not rows:
            return ["No data to display."]
        
        # Prepare headers
        headers = list(columns)
        if show_row_numbers:
            headers = ["#"] + headers
        
        # Convert all values to strings and truncate
        str_rows = []
        for i, row in enumerate(rows):
            str_row = [Display.truncate_value(val) for val in row]
            if show_row_numbers:
                str_row = [str(i + 1)] + str_row
            str_rows.append(str_row)
        
        # Calculate column widths
        col_widths = []
        for i, header in enumerate(headers):
            max_width = len(header)
            for row in str_rows:
                if i < len(row):
                    max_width = max(max_width, len(row[i]))
            col_widths.append(min(max_width, MAX_COLUMN_WIDTH))
        
        # Build table lines
        lines = []
        
        # Header separator
        sep_line = "+" + "+".join("-" * (w + 2) for w in col_widths) + "+"
        lines.append(sep_line)
        
        # Header row
        header_cells = [h.upper().center(col_widths[i]) for i, h in enumerate(headers)]
        lines.append("| " + " | ".join(header_cells) + " |")
        lines.append(sep_line)
        
        # Data rows
        for row in str_rows:
            cells = []
            for i, val in enumerate(row):
                if i < len(col_widths):
                    cells.append(val.ljust(col_widths[i]))
            lines.append("| " + " | ".join(cells) + " |")
        
        lines.append(sep_line)
        
        return lines
    
    @staticmethod
    def print_table(rows: List[Tuple], columns: List[str], 
                    show_row_numbers: bool = True):
        """Print formatted ASCII table."""
        lines = Display.format_table(rows, columns, show_row_numbers)
        for line in lines:
            print(line)
    
    @staticmethod
    def print_paginated_results(rows: List[Tuple], columns: List[str],
                                  query_name: str, execution_time: float = None,
                                  sort_info: str = None) -> Optional[str]:
        """
        Display paginated query results with navigation.
        
        Args:
            rows: All result rows
            columns: Column names
            query_name: Name of the query for display
            execution_time: Query execution time in seconds
            sort_info: Description of sort order
            
        Returns:
            User's navigation choice: 'b' for back, 'm' for main menu, 'q' for quit, or None
        """
        if not rows:
            print("\nNo results found.")
            Display.wait_for_enter()
            return None
        
        total_rows = len(rows)
        current_page = 0
        total_pages = (total_rows + ROWS_PER_PAGE - 1) // ROWS_PER_PAGE
        
        while True:
            Display.clear_screen()
            print(f"Query: {query_name}")
            if execution_time:
                print(f"Execution time: {execution_time:.2f}s")
            print()
            
            # Get current page rows
            start_idx = current_page * ROWS_PER_PAGE
            end_idx = min(start_idx + ROWS_PER_PAGE, total_rows)
            page_rows = rows[start_idx:end_idx]
            
            # Adjust row numbers for current page
            Display.print_table(page_rows, columns, show_row_numbers=True)
            
            # Fix row numbers in display
            print(f"\nShowing results {start_idx + 1}-{end_idx} of {total_rows}")
            if sort_info:
                print(f"Sorted by: {sort_info}")
            
            Display.print_separator()
            print("Options:")
            
            if current_page < total_pages - 1:
                print(f"  [n] Next page ({end_idx + 1}-{min(end_idx + ROWS_PER_PAGE, total_rows)})")
            if current_page > 0:
                print(f"  [p] Previous page")
            if total_rows > ROWS_PER_PAGE:
                print(f"  [a] Show all results (warning: {total_rows} rows)")
            print("  [e] Export all results to CSV")
            print("  [b] Back")
            print("  [m] Main menu")
            print("  [q] Quit")
            
            choice = Display.get_input()
            
            if choice.lower() == 'n' and current_page < total_pages - 1:
                current_page += 1
            elif choice.lower() == 'p' and current_page > 0:
                current_page -= 1
            elif choice.lower() == 'a':
                Display.clear_screen()
                print(f"Query: {query_name}")
                print(f"Showing all {total_rows} results:\n")
                Display.print_table(rows, columns)
                Display.wait_for_enter()
            elif choice.lower() == 'e':
                Display.export_to_csv(rows, columns, query_name)
                Display.wait_for_enter()
            elif choice.lower() == 'b':
                return 'b'
            elif choice.lower() == 'm':
                return 'm'
            elif choice.lower() == 'q':
                return 'q'
    
    @staticmethod
    def export_to_csv(rows: List[Tuple], columns: List[str], 
                      query_name: str) -> str:
        """
        Export query results to a CSV file.
        
        Args:
            rows: Data rows
            columns: Column names
            query_name: Name for the export file
            
        Returns:
            Path to the exported file
        """
        # Create export directory if it doesn't exist
        os.makedirs(EXPORT_DIRECTORY, exist_ok=True)
        
        # Generate filename
        safe_name = "".join(c if c.isalnum() or c in (' ', '-', '_') else '_' 
                           for c in query_name)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{safe_name}_{timestamp}.csv"
        filepath = os.path.join(EXPORT_DIRECTORY, filename)
        
        try:
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(columns)
                writer.writerows(rows)
            
            print(f"\nResults exported to: {filepath}")
            return filepath
        except Exception as e:
            print(f"\nExport failed: {e}")
            return ""
    
    @staticmethod
    def print_progress(message: str, current: int = None, total: int = None):
        """Print a progress message."""
        if current is not None and total is not None:
            pct = (current / total) * 100 if total > 0 else 0
            print(f"\r{message} [{current}/{total}] {pct:.1f}%", end='', flush=True)
        else:
            print(f"{message}", flush=True)
    
    @staticmethod
    def print_success(message: str):
        """Print a success message."""
        print(f"✓ {message}")
    
    @staticmethod
    def print_error(message: str):
        """Print an error message."""
        print(f"✗ Error: {message}")
    
    @staticmethod
    def print_warning(message: str):
        """Print a warning message."""
        print(f"⚠ Warning: {message}")
    
    @staticmethod
    def print_info(message: str):
        """Print an info message."""
        print(f"ℹ {message}")