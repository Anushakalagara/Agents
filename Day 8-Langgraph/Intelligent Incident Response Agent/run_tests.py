from pathlib import Path
import sys
import unittest
if __name__ == "__main__":
    base_dir = Path(__file__).resolve().parent
    sys.path.insert(0, str(base_dir))
    suite = unittest.defaultTestLoader.discover(
        start_dir=str(base_dir / "tests"),
        pattern="test_*.py",
        top_level_dir=str(base_dir),
    )
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    raise SystemExit(0 if result.wasSuccessful() else 1)