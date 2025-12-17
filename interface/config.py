"""
Configuration settings for the FIFA World Cup Database Query System.

Update the database credentials before running the application.
"""

# =============================================================================
# Database Configuration
# =============================================================================

DB_CONFIG = {
    "server": "uranium.cs.umanitoba.ca",
    "database": "cs3380",
    "user": "dod2",      # username
    "password": "8005501",  # password
}

# =============================================================================
# Application Settings
# =============================================================================

# Number of rows to display per page in query results
ROWS_PER_PAGE = 10

# Directory containing CSV files for database repopulation
CSV_DIRECTORY = "./csv"

# Maximum column width for display (characters)
MAX_COLUMN_WIDTH = 40

# Export directory for CSV exports
EXPORT_DIRECTORY = "./exports"
