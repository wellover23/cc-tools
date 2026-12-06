"""cc-stress の入力生成器（gen.py）用のヘルパー。

一様乱数だけでは出にくい「境界の値」「全部同じ」「ソート済み」「パスや星型の木」などを、
一定の割合で混ぜて出す。使い方:

    from ccgen import *
    n = size(1, 8)
    a = arr(n, -10**9, 10**9)
    print(n)
    print(*a)

コマンドライン第1引数が整数なら、import した時点でそれを乱数のシードにする
（cc-stress はシードを第1引数で渡すので、同じシードなら同じ入力になる）。
乱数は標準の random モジュールを共有しているので、random.randint などと混ぜて使ってよい。
"""

from __future__ import annotations  # PyPy 3.9 などでも型注釈で落ちないように

import random
import sys

__all__ = ["seed", "chance", "pick", "ri", "size", "arr", "distinct", "perm",
           "string", "tree", "graph", "shuffled"]

EDGE = 0.25  # ri() が境界の値を返す確率

ARR_SHAPES = {"random": 8, "same": 1, "asc": 1, "desc": 1, "few": 2, "extreme": 1, "zigzag": 1}
DISTINCT_SHAPES = {"random": 6, "asc": 1, "desc": 1, "edge": 1}
PERM_SHAPES = {"random": 6, "identity": 1, "reverse": 1, "swap": 1, "rotate": 1}
STRING_SHAPES = {"random": 6, "same": 1, "periodic": 1, "palindrome": 1, "sorted": 1}
TREE_SHAPES = {"random": 4, "path": 1, "star": 1, "caterpillar": 1, "binary": 1, "deep": 1}


def seed(s=None) -> None:
    """乱数のシードを設定する（import 時に自動で設定されるので、普通は呼ばなくてよい）。"""
    random.seed(s)


def _auto_seed() -> None:
    if len(sys.argv) > 1:
        try:
            random.seed(int(sys.argv[1]))
        except ValueError:
            pass


_auto_seed()


def chance(p: float) -> bool:
    """確率 p で True。"""
    return random.random() < p


def pick(*xs):
    """引数（または1つのリスト）からランダムに1つ選ぶ。pick(1, 2, 10) / pick([1, 2, 10])"""
    if len(xs) == 1 and isinstance(xs[0], (list, tuple, range, str)):
        xs = xs[0]
    if len(xs) == 0:
        raise ValueError("pick: 候補がありません")
    return random.choice(xs)  # range でも全要素を展開しない


def _check_range(name: str, lo: int, hi: int) -> None:
    if lo > hi:
        raise ValueError(f"{name}: lo={lo} > hi={hi}")


def _check_n(name: str, n: int, least: int = 0) -> None:
    if n < least:
        raise ValueError(f"{name}: n は {least} 以上にしてください（指定: {n}）")


def _choose_shape(name: str, shapes: dict, shape: str | None) -> str:
    if shape is None:
        return random.choices(list(shapes), weights=list(shapes.values()))[0]
    if shape not in shapes:
        raise ValueError(f"{name}: shape は {', '.join(shapes)} のどれか（指定: {shape!r}）")
    return shape


def ri(lo: int, hi: int, edge: float = EDGE) -> int:
    """lo 以上 hi 以下の整数。確率 edge で境界の値（lo, lo+1, hi-1, hi）のどれかを返す。
    範囲が 0 をまたぐとき（lo < 0 < hi）は -1, 0, 1 も境界の値に含める（符号ミスやゼロ除算向け）。"""
    _check_range("ri", lo, hi)
    if chance(edge):
        cand = {lo, min(lo + 1, hi), max(hi - 1, lo), hi}
        if lo < 0 < hi:
            cand |= {-1, 0, 1}
        return random.choice(sorted(cand))
    return random.randint(lo, hi)


def size(lo: int, hi: int) -> int:
    """要素数などの大きさ。lo（とくに 1）や hi ちょうどが出やすい。"""
    return ri(lo, hi, edge=0.35)


def arr(n: int, lo: int, hi: int, shape: str | None = None) -> list[int]:
    """長さ n の整数列（各要素 lo 以上 hi 以下）。

    shape を省くと次からランダムに選ぶ:
      random  各要素を ri() で（境界の値も混ざる）
      same    全部同じ値
      asc     昇順（広義）      desc  降順（広義）
      few     2〜3 種類の値だけ（重複だらけ）
      extreme 各要素が lo か hi
      zigzag  lo と hi が交互
    """
    _check_n("arr", n)
    _check_range("arr", lo, hi)
    s = _choose_shape("arr", ARR_SHAPES, shape)
    if s == "same":
        v = ri(lo, hi)
        return [v] * n
    if s in ("asc", "desc"):
        a = sorted(ri(lo, hi) for _ in range(n))
        return a if s == "asc" else a[::-1]
    if s == "few":
        vals = [ri(lo, hi) for _ in range(random.randint(2, 3))]
        return [random.choice(vals) for _ in range(n)]
    if s == "extreme":
        return [random.choice((lo, hi)) for _ in range(n)]
    if s == "zigzag":
        first = random.choice((lo, hi))
        other = hi if first == lo else lo
        return [first if i % 2 == 0 else other for i in range(n)]
    return [ri(lo, hi) for _ in range(n)]


def distinct(n: int, lo: int, hi: int, shape: str | None = None) -> list[int]:
    """互いに異なる n 個の整数（lo 以上 hi 以下）。

    shape: random / asc / desc / edge（lo, hi を必ず含む）
    """
    _check_n("distinct", n)
    _check_range("distinct", lo, hi)
    if hi - lo + 1 < n:
        raise ValueError(f"distinct: {lo}..{hi} から {n} 個の異なる値は取れません")
    s = _choose_shape("distinct", DISTINCT_SHAPES, shape)
    if s == "edge" and n == 1:
        return [random.choice((lo, hi))]
    if s == "edge" and n >= 2:
        rest = random.sample(range(lo + 1, hi), n - 2) if n > 2 else []
        a = [lo, hi] + rest
        random.shuffle(a)
        return a
    a = random.sample(range(lo, hi + 1), n)
    if s == "asc":
        a.sort()
    elif s == "desc":
        a.sort(reverse=True)
    return a


def perm(n: int, base: int = 1, shape: str | None = None) -> list[int]:
    """base 始まりの長さ n の順列。

    shape: random / identity / reverse / swap（恒等順列から1回だけ交換）/ rotate（巡回シフト）
    """
    _check_n("perm", n)
    s = _choose_shape("perm", PERM_SHAPES, shape)
    p = list(range(base, base + n))
    if s == "random":
        random.shuffle(p)
    elif s == "reverse":
        p.reverse()
    elif s == "swap" and n >= 2:
        i, j = random.sample(range(n), 2)
        p[i], p[j] = p[j], p[i]
    elif s == "rotate" and n >= 2:
        k = random.randint(1, n - 1)
        p = p[k:] + p[:k]
    return p


def string(n: int, chars: str = "ab", shape: str | None = None) -> str:
    """長さ n の文字列（chars の文字だけを使う）。

    shape: random / same（1種類の文字だけ）/ periodic（周期 1〜3 の繰り返し）/
           palindrome（回文）/ sorted（文字がソート済み）
    """
    _check_n("string", n)
    if not chars:
        raise ValueError("string: chars が空です")
    s = _choose_shape("string", STRING_SHAPES, shape)
    if s == "same":
        return random.choice(chars) * n
    if s == "periodic":
        unit = "".join(random.choice(chars) for _ in range(random.randint(1, 3)))
        return (unit * (n // len(unit) + 1))[:n]
    if s == "palindrome":
        half = [random.choice(chars) for _ in range((n + 1) // 2)]
        return "".join(half + half[: n // 2][::-1])
    t = [random.choice(chars) for _ in range(n)]
    return "".join(sorted(t)) if s == "sorted" else "".join(t)


def shuffled(xs) -> list:
    """xs をシャッフルした新しいリスト。"""
    ys = list(xs)
    random.shuffle(ys)
    return ys


def tree(n: int, base: int = 1, shape: str | None = None, relabel: bool = True) -> list[tuple[int, int]]:
    """頂点 base..base+n-1 の木の辺のリスト（n-1 本）。

    shape: random / path（一直線）/ star（星型）/ caterpillar（パスに葉が生えた形）/
           binary（完全二分木に近い形）/ deep（各頂点の親が直前の数頂点から選ばれる、深い木）
    relabel=True なら頂点番号と辺の順番・向きをシャッフルする（形の特徴は保つ）。
    """
    _check_n("tree", n, least=1)
    s = _choose_shape("tree", TREE_SHAPES, shape)
    parent = [-1] * n  # 頂点 0..n-1 で作り、最後に番号を振り直す
    for v in range(1, n):
        if s == "path":
            parent[v] = v - 1
        elif s == "star":
            parent[v] = 0
        elif s == "caterpillar":
            spine = max(1, n // 2)
            parent[v] = v - 1 if v < spine else random.randrange(spine)
        elif s == "binary":
            parent[v] = (v - 1) // 2
        elif s == "deep":
            parent[v] = random.randint(max(0, v - 3), v - 1)
        else:
            parent[v] = random.randrange(v)
    label = list(range(n))
    if relabel:
        random.shuffle(label)
    edges = []
    for v in range(1, n):
        a, b = label[parent[v]] + base, label[v] + base
        if relabel and chance(0.5):
            a, b = b, a
        edges.append((a, b))
    if relabel:
        random.shuffle(edges)
    return edges


def graph(n: int, m: int, base: int = 1, connected: bool = False) -> list[tuple[int, int]]:
    """頂点 base..base+n-1、辺 m 本の単純無向グラフ（自己ループ・多重辺なし）。

    connected=True なら連結にする（m >= n-1 が必要）。
    """
    _check_n("graph", n)
    max_m = n * (n - 1) // 2
    if not 0 <= m <= max_m:
        raise ValueError(f"graph: 頂点 {n} の単純グラフの辺は 0..{max_m} 本です（指定: {m}）")
    if connected and n >= 1 and m < n - 1:
        raise ValueError(f"graph: 連結にするには m >= {n - 1} が必要です（指定: {m}）")
    used: set[tuple[int, int]] = set()
    edges: list[tuple[int, int]] = []

    def add(a: int, b: int) -> None:
        key = (min(a, b), max(a, b))
        used.add(key)
        edges.append((a, b) if chance(0.5) else (b, a))

    if connected and n >= 2:
        for a, b in tree(n, base=base):
            add(a, b)
    rest = m - len(edges)
    if m > max_m // 2:
        # 密なグラフは、残っている辺の候補から選ぶ
        cand = [(a, b) for a in range(base, base + n) for b in range(a + 1, base + n)
                if (a, b) not in used]
        for a, b in random.sample(cand, rest):
            add(a, b)
    else:
        while len(edges) < m:
            a, b = random.sample(range(base, base + n), 2)
            if (min(a, b), max(a, b)) not in used:
                add(a, b)
    random.shuffle(edges)
    return edges
