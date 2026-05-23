#!/usr/bin/env python3
import sys
from pathlib import Path


sys.setrecursionlimit(1_000_000)

ROOT = Path(__file__).resolve().parent
TRANSCRIPT_PATH = ROOT / "transcript.txt"
ANSWERS_PATH = ROOT / "answers.txt"
META_PATH = ROOT / "meta.txt"

N = 120_000
Q = 150_000
POOL_SIZE = 8192
WEIGHT_LIMIT = 1000
SEED = 0xC0FFEE1234ABCDEF


class XorShift64:
    def __init__(self, seed: int):
        self.state = seed & ((1 << 64) - 1)

    def next(self) -> int:
        x = self.state
        x ^= (x << 7) & ((1 << 64) - 1)
        x ^= x >> 9
        x ^= (x << 8) & ((1 << 64) - 1)
        self.state = x & ((1 << 64) - 1)
        return self.state

    def randint(self, left: int, right: int) -> int:
        return left + self.next() % (right - left + 1)


class CentroidOracle:
    def __init__(self, graph: list[list[tuple[int, int]]]):
        self.graph = graph
        self.n = len(graph) - 1
        self.subtree = [0] * (self.n + 1)
        self.removed = [False] * (self.n + 1)
        self.paths = [[] for _ in range(self.n + 1)]
        self.heaps_add = [[] for _ in range(self.n + 1)]
        self.heaps_del = [[] for _ in range(self.n + 1)]
        self.active = [False] * (self.n + 1)
        self._decompose(1)

    def _compute_subtree(self, node: int, parent: int) -> None:
        self.subtree[node] = 1
        for to, _ in self.graph[node]:
            if to == parent or self.removed[to]:
                continue
            self._compute_subtree(to, node)
            self.subtree[node] += self.subtree[to]

    def _find_centroid(self, node: int, parent: int, total: int) -> int:
        for to, _ in self.graph[node]:
            if to == parent or self.removed[to]:
                continue
            if self.subtree[to] > total // 2:
                return self._find_centroid(to, node, total)
        return node

    def _collect(self, node: int, parent: int, centroid: int, dist: int) -> None:
        self.paths[node].append((centroid, dist))
        for to, weight in self.graph[node]:
            if to == parent or self.removed[to]:
                continue
            self._collect(to, node, centroid, dist + weight)

    def _decompose(self, entry: int) -> None:
        self._compute_subtree(entry, 0)
        centroid = self._find_centroid(entry, 0, self.subtree[entry])
        self.removed[centroid] = True
        self._collect(centroid, 0, centroid, 0)
        for to, _ in self.graph[centroid]:
            if not self.removed[to]:
                self._decompose(to)

    def toggle(self, node: int) -> None:
        self.active[node] = not self.active[node]
        target = self.heaps_add if self.active[node] else self.heaps_del
        for centroid, dist in self.paths[node]:
            import heapq

            heapq.heappush(target[centroid], dist)

    def ask(self, node: int) -> int:
        import heapq

        best = 10**30
        for centroid, dist in self.paths[node]:
            add_heap = self.heaps_add[centroid]
            del_heap = self.heaps_del[centroid]
            while add_heap and del_heap and add_heap[0] == del_heap[0]:
                heapq.heappop(add_heap)
                heapq.heappop(del_heap)
            if add_heap:
                best = min(best, dist + add_heap[0])
        return best


def build_tree(rng: XorShift64) -> tuple[list[tuple[int, int, int]], list[list[tuple[int, int]]]]:
    edges: list[tuple[int, int, int]] = []
    graph = [[] for _ in range(N + 1)]
    for node in range(2, N + 1):
        center = node // 2
        left = max(1, center - 128)
        right = min(node - 1, center + 128)
        parent = rng.randint(left, right)
        weight = rng.randint(1, WEIGHT_LIMIT)
        edges.append((parent, node, weight))
        graph[parent].append((node, weight))
        graph[node].append((parent, weight))
    return edges, graph


def choose_pool(rng: XorShift64) -> list[int]:
    seen = set()
    pool = []
    while len(pool) < min(POOL_SIZE, N):
        value = rng.randint(1, N)
        if value not in seen:
            seen.add(value)
            pool.append(value)
    return pool


def generate_dataset() -> tuple[str, str, str]:
    rng = XorShift64(SEED)
    edges, graph = build_tree(rng)
    oracle = CentroidOracle(graph)
    pool = choose_pool(rng)

    initial = pool[rng.randint(0, len(pool) - 1)]
    oracle.toggle(initial)
    active_count = 1

    transcript_lines = [f"{N} {Q} {initial}"]
    transcript_lines.extend(f"{u} {v} {w}" for u, v, w in edges)
    answer_lines: list[str] = []

    target_low = len(pool) // 6
    target_high = len(pool) // 3

    for _ in range(Q):
        want_toggle = rng.randint(0, 9) < 4
        if want_toggle:
            if active_count <= target_low:
                desired_active = False
            elif active_count >= target_high:
                desired_active = True
            else:
                desired_active = rng.randint(0, 1) == 1

            node = pool[rng.randint(0, len(pool) - 1)]
            attempts = 0
            while oracle.active[node] != desired_active or (active_count == 1 and desired_active):
                node = pool[rng.randint(0, len(pool) - 1)]
                attempts += 1
                if attempts > 1000:
                    desired_active = False
            oracle.toggle(node)
            active_count += -1 if desired_active else 1
            transcript_lines.append(f"TOGGLE {node}")
        else:
            node = rng.randint(1, N)
            transcript_lines.append(f"ASK {node}")
            answer_lines.append(str(oracle.ask(node)))

    meta = "\n".join(
        [
            f"n={N}",
            f"q={Q}",
            f"answers={len(answer_lines)}",
            f"pool={len(pool)}",
            "",
        ]
    )
    return "\n".join(transcript_lines) + "\n", "\n".join(answer_lines) + "\n", meta


def main() -> None:
    transcript, answers, meta = generate_dataset()
    TRANSCRIPT_PATH.write_text(transcript, encoding="utf-8")
    ANSWERS_PATH.write_text(answers, encoding="utf-8")
    META_PATH.write_text(meta, encoding="utf-8")
    print(TRANSCRIPT_PATH)
    print(ANSWERS_PATH)
    print(META_PATH)


if __name__ == "__main__":
    main()
