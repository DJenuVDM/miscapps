#!/usr/bin/env python3
"""MiscApps — personal miscellaneous app launcher."""

import sys
import os

# Ensure the package directory is on the path when run directly
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from miscapps.app import MiscAppsApplication

def main():
    app = MiscAppsApplication()
    return app.run(sys.argv)

if __name__ == "__main__":
    sys.exit(main())
