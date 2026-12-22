import sys
from pathlib import Path
import unittest

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root))
tests = unittest.defaultTestLoader.discover(str(root))
sys.exit(not unittest.TextTestRunner().run(tests).wasSuccessful())
