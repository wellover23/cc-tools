"""lib/ccgen.py のテスト。実行: python3 -m unittest discover -s tests"""

import os
import random
import subprocess
import sys
import unittest
from collections import Counter
from pathlib import Path

LIB = Path(__file__).resolve().parent.parent / "lib"
sys.path.insert(0, str(LIB))

import ccgen  # noqa: E402
from ccgen import arr, chance, distinct, graph, perm, pick, ri, shuffled, size, string, tree  # noqa: E402


def connected(n: int, edges, base: int = 1) -> bool:
    adj = {v: [] for v in range(base, base + n)}
    for a, b in edges:
        adj[a].append(b)
        adj[b].append(a)
    seen = {base}
    stack = [base]
    while stack:
        v = stack.pop()
        for w in adj[v]:
            if w not in seen:
                seen.add(w)
                stack.append(w)
    return len(seen) == n


class TestCcgen(unittest.TestCase):
    def setUp(self):
        random.seed(12345)

    def test_ri_range_and_edges(self):
        lo, hi = 1, 10**9
        xs = [ri(lo, hi) for _ in range(20000)]
        self.assertTrue(all(lo <= x <= hi for x in xs))
        edge_rate = sum(x in (lo, lo + 1, hi - 1, hi) for x in xs) / len(xs)
        self.assertTrue(0.2 < edge_rate < 0.3, edge_rate)
        self.assertEqual(ri(5, 5), 5)
        self.assertTrue(all(ri(3, 4) in (3, 4) for _ in range(100)))
        with self.assertRaises(ValueError):
            ri(2, 1)

    def test_ri_zero_when_range_crosses_it(self):
        xs = Counter(ri(-10**9, 10**9) for _ in range(20000))
        for v in (-1, 0, 1):
            self.assertGreater(xs[v], 300, (v, xs[v]))  # 一様なら ほぼ 0 回
        self.assertEqual(Counter(ri(1, 10**9) for _ in range(5000))[0], 0)  # 範囲外は出さない

    def test_pick_chance_shuffled(self):
        self.assertIn(pick(1, 2, 3), (1, 2, 3))
        self.assertIn(pick([4, 5]), (4, 5))
        self.assertIn(pick("xy"), "xy")
        self.assertTrue(0 <= pick(range(10**18)) < 10**18)  # 巨大な range でも展開しない
        with self.assertRaises(ValueError):
            pick([])
        with self.assertRaises(ValueError):
            pick()
        self.assertTrue(chance(1.0))
        self.assertFalse(chance(0.0))
        rate = sum(chance(0.3) for _ in range(10000)) / 10000
        self.assertTrue(0.25 < rate < 0.35, rate)
        xs = [1, 2, 3, 4, 5]
        ys = shuffled(xs)
        self.assertEqual(xs, [1, 2, 3, 4, 5])  # 元のリストは変えない
        self.assertEqual(sorted(ys), xs)

    def test_negative_n(self):
        for f in (lambda: arr(-1, 1, 2), lambda: distinct(-1, 1, 2), lambda: perm(-1),
                  lambda: string(-1), lambda: tree(0), lambda: graph(-1, 1), lambda: graph(-3, 0)):
            with self.assertRaises(ValueError):
                f()

    def test_size_hits_bounds(self):
        xs = Counter(size(1, 100) for _ in range(5000))
        self.assertTrue(xs[1] > 200 and xs[100] > 200, (xs[1], xs[100]))
        self.assertTrue(all(1 <= x <= 100 for x in xs))

    def test_arr_shapes(self):
        for shape in ccgen.ARR_SHAPES:
            for n in (0, 1, 2, 7):
                a = arr(n, -5, 5, shape=shape)
                self.assertEqual(len(a), n)
                self.assertTrue(all(-5 <= x <= 5 for x in a), (shape, a))
        a = arr(10, 1, 100, shape="same")
        self.assertEqual(len(set(a)), 1)
        a = arr(10, 1, 100, shape="asc")
        self.assertEqual(a, sorted(a))
        a = arr(10, 1, 100, shape="desc")
        self.assertEqual(a, sorted(a, reverse=True))
        self.assertLessEqual(len(set(arr(50, 1, 10**9, shape="few"))), 3)
        self.assertTrue(set(arr(20, 1, 9, shape="extreme")) <= {1, 9})
        z = arr(6, 1, 9, shape="zigzag")
        self.assertTrue(set(z) == {1, 9} and all(z[i] != z[i + 1] for i in range(5)))
        with self.assertRaises(ValueError):
            arr(3, 1, 9, shape="nope")

    def test_arr_mixes_shapes(self):
        seen_same = seen_sorted = False
        for _ in range(500):
            a = arr(6, 1, 10**9)
            seen_same |= len(set(a)) == 1
            seen_sorted |= a == sorted(a) and len(set(a)) > 1
        self.assertTrue(seen_same and seen_sorted)

    def test_distinct(self):
        for shape in ccgen.DISTINCT_SHAPES:
            for n in (0, 1, 2, 5, 10):
                a = distinct(n, 1, 10, shape=shape)
                self.assertEqual(len(a), n)
                self.assertEqual(len(set(a)), n)
                self.assertTrue(all(1 <= x <= 10 for x in a))
        a = distinct(4, 1, 10**9, shape="edge")
        self.assertIn(1, a)
        self.assertIn(10**9, a)
        self.assertTrue(all(distinct(1, 1, 10**9, shape="edge")[0] in (1, 10**9) for _ in range(50)))
        a = distinct(5, 1, 10**18, shape="asc")  # 広い範囲でも動く
        self.assertEqual(a, sorted(a))
        with self.assertRaises(ValueError):
            distinct(11, 1, 10)

    def test_perm(self):
        for shape in ccgen.PERM_SHAPES:
            for n in (0, 1, 2, 5):
                for base in (0, 1):
                    p = perm(n, base=base, shape=shape)
                    self.assertEqual(sorted(p), list(range(base, base + n)))
        self.assertEqual(perm(4, shape="identity"), [1, 2, 3, 4])
        self.assertEqual(perm(4, shape="reverse"), [4, 3, 2, 1])
        for _ in range(50):
            p = perm(6, shape="swap")
            self.assertEqual(sum(x != i + 1 for i, x in enumerate(p)), 2)  # 2 か所だけ違う
            r = perm(6, shape="rotate")
            k = r.index(1)
            self.assertNotEqual(k, 0)
            self.assertEqual(r[k:] + r[:k], [1, 2, 3, 4, 5, 6])  # 巡回シフト

    def test_string(self):
        for shape in ccgen.STRING_SHAPES:
            for n in (0, 1, 2, 7):
                t = string(n, "abc", shape=shape)
                self.assertEqual(len(t), n)
                self.assertTrue(set(t) <= set("abc"))
        t = string(9, "xyz", shape="palindrome")
        self.assertEqual(t, t[::-1])
        self.assertEqual(len(set(string(9, "xyz", shape="same"))), 1)
        t = string(9, "xyz", shape="sorted")
        self.assertEqual(t, "".join(sorted(t)))
        for _ in range(50):
            t = string(12, "abc", shape="periodic")
            self.assertTrue(any(all(t[i] == t[i % p] for i in range(12)) for p in (1, 2, 3)), t)
        with self.assertRaises(ValueError):
            string(3, "")

    def test_tree(self):
        for shape in ccgen.TREE_SHAPES:
            for n in (1, 2, 3, 10, 30):
                for base in (0, 1):
                    e = tree(n, base=base, shape=shape)
                    self.assertEqual(len(e), n - 1)
                    self.assertTrue(all(a != b for a, b in e))
                    self.assertTrue(all(base <= v < base + n for ed in e for v in ed))
                    self.assertTrue(connected(n, e, base), (shape, n, e))
        e = tree(6, shape="path", relabel=False)
        self.assertEqual(e, [(1, 2), (2, 3), (3, 4), (4, 5), (5, 6)])  # relabel=False は番号そのまま
        self.assertEqual(tree(4, base=0, shape="star", relabel=False), [(0, 1), (0, 2), (0, 3)])
        deg = Counter(v for ed in tree(10, shape="path") for v in ed)
        self.assertLessEqual(max(deg.values()), 2)
        deg = Counter(v for ed in tree(10, shape="star") for v in ed)
        self.assertEqual(max(deg.values()), 9)

    def test_graph(self):
        for n, m, conn in [(1, 0, False), (5, 0, False), (5, 4, True), (5, 10, True),
                           (4, 6, True), (6, 9, True), (8, 3, False), (20, 150, False)]:
            for base in (0, 1):
                e = graph(n, m, base=base, connected=conn)
                self.assertEqual(len(e), m)
                keys = {(min(a, b), max(a, b)) for a, b in e}
                self.assertEqual(len(keys), m)  # 多重辺なし
                self.assertTrue(all(a != b for a, b in e))  # 自己ループなし
                self.assertTrue(all(base <= v < base + n for ed in e for v in ed))
                if conn:
                    self.assertTrue(connected(n, e, base), (n, m, e))
        with self.assertRaises(ValueError):
            graph(4, 7)
        with self.assertRaises(ValueError):
            graph(5, 3, connected=True)

    def test_auto_seed_from_argv(self):
        code = "import ccgen; print(ccgen.arr(5, 1, 10**9))"
        env = {**os.environ, "PYTHONPATH": str(LIB)}

        def run(seed):
            return subprocess.run([sys.executable, "-c", code, str(seed)], capture_output=True,
                                  text=True, env=env, check=True).stdout

        self.assertEqual(run(7), run(7))
        self.assertNotEqual(run(7), run(8))


if __name__ == "__main__":
    unittest.main()
