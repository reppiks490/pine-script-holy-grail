from types import SimpleNamespace
from unittest import TestCase, main

import numpy as np
import search


class Reproducibility(TestCase):
    def test_deduplication_cannot_change_with_batch_size(self):
        n = 65
        days = (4 + np.arange(n) // 5 * 7 + np.arange(n) % 5).astype(np.int32)
        t = np.empty(2 * n, np.int64)
        t[::2] = days * 1440 + 510
        t[1::2] = t[::2] + 1
        idx = np.arange(0, 2 * n, 2, dtype=np.int32)
        a = SimpleNamespace(
            t=t,
            idx=idx,
            days=days,
            slot=np.full(n, 2, np.int8),
            wk=np.arange(n) // 5,
            first=4,
            last=days[-1],
            nweek=13,
        )
        masks = np.array([[3] * n, [1] * n, [1, 1, 1, 1, 0] * 13], np.uint8)
        b = SimpleNamespace(
            sample=a, groups=["event", "clock"], masks=masks, names=["Any", "A", "B"]
        )
        r = np.array([[1, 0, 1440], [2, 0, 1440]], np.int32)
        pnl = np.repeat(np.tile([50, 50, -10, 50, -200], 13), 2)
        pnl = np.tile(pnl[:, None], (1, len(search.EXITS))).astype(np.int32)
        ends = np.tile(np.repeat(idx + 1, 2)[:, None], (1, len(search.EXITS)))
        a1 = search.search(b, r, (pnl, ends), batch=1)
        a2 = search.search(b, r, (pnl, ends), batch=2)
        self.assertEqual(a1["shortlist"], a2["shortlist"])
        self.assertEqual(a1["shortlist"]["weekly"]["weekly_limit"], 4)
        self.assertEqual(a1["shortlist"]["weekly"]["config_id"], 0)


if __name__ == "__main__":
    main()
