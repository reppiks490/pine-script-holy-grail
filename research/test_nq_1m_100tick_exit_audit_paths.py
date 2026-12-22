from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parents[1]
RESEARCH_ROOT = REPO_ROOT / "research"
sys.path.insert(0, str(RESEARCH_ROOT))
SPEC = spec_from_file_location(
    "repo_nq_1m_100tick_exit_audit",
    RESEARCH_ROOT / "nq_1m_100tick_exit_audit.py",
)
audit = module_from_spec(SPEC)
SPEC.loader.exec_module(audit)


class AuditSourcePathTests(unittest.TestCase):
    def test_audit_resolves_repo_pine_and_workspace_export_paths(self):
        repo_root = REPO_ROOT
        workspace_root = Path("/workspace")

        self.assertEqual(
            audit.PINE,
            repo_root / "pine" / "icarus_free_1m_supertrend_candidate.pine",
        )
        self.assertEqual(
            audit.TICKS,
            workspace_root / "user_nq_tick_exports" / "NQ_100tick.csv",
        )
        self.assertTrue(audit.PINE.is_file())
        self.assertTrue(audit.TICKS.is_file())
        self.assertEqual(audit.source(audit.PINE)["file"],
                         "pine/icarus_free_1m_supertrend_candidate.pine")
        self.assertEqual(audit.source(audit.TICKS)["file"],
                         "user_nq_tick_exports/NQ_100tick.csv")


if __name__ == "__main__":
    unittest.main()
