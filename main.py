#!/usr/bin/env python3
"""
FIFA World Cup Database Query System
=====================================
Main entry point for the command-line interface.

Usage:
    python main.py

Author: COMP3380 - Group 44
"""

import sys
from interface.app import WorldCupApp


def main():
    """Main entry point."""
    try:
        app = WorldCupApp()
        app.run()
    except KeyboardInterrupt:
        print("\n\nApplication interrupted. Goodbye!")
        sys.exit(0)
    except Exception as e:
        print(f"\nFatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
