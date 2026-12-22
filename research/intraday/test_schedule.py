from unittest import TestCase, main

import numpy as np
from data import Sample, day_number


class Schedule(TestCase):
    def test_shortened_mourning_day_reverts_to_flat(self):
        m = np.array([120, 510, 569, 1080] * 3, np.int32)
        d = np.repeat([day_number("2025-01-09") + j for j in [-1, 0, 1]], 4)
        t = d.astype(np.int64) * 1440 + m + 300
        q = np.tile([400, 401, 399, 400], (len(m), 1)).astype(np.int32)
        a = Sample("fixture", None, d[0], d[-1], t, q, np.ones(len(m)), d, m)
        self.assertEqual(a.idx.tolist(), [0, 1, 2, 8, 9, 10])


if __name__ == "__main__":
    main()
