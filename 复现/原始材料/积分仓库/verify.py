"""Discover all test files in the repository, including non-package directories."""
from pathlib import Path
import sys
import unittest

def main():
    root = Path(__file__).resolve().parent
    suite = unittest.TestSuite()
    for test in sorted(root.rglob('test_*.py')):
        suite.addTests(unittest.TestLoader().discover(str(test.parent),pattern=test.name))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.testsRun and result.wasSuccessful() and not result.skipped else 1

if __name__=='__main__':
    sys.exit(main())
