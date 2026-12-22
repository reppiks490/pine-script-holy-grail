from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parent.parent
LEDGER_DIR = ROOT / "research" / "mobius-corrected-ledger"


class MobiusLedgerFormatTests(unittest.TestCase):
    def test_mobius_ledgers_have_unix_line_endings(self):
        for path in LEDGER_DIR.glob("*.csv"):
            with self.subTest(path=path.name):
                self.assertNotIn(b"\r", path.read_bytes())

    def test_mobius_runner_writes_unix_line_endings(self):
        source = (LEDGER_DIR / "mobius_reversal_ledger.py").read_text()
        self.assertEqual(source.count('lineterminator="\\n"'), 2)
