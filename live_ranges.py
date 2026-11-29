"""Construção dos intervalos de vivacidade (LRs) globais da função."""
from dataclasses import fields, is_dataclass, replace

from ir import defs


class _UnionFind:
    def __init__(self):
        self._parent = {}
        self._rank = {}

    def add(self, item):
        if item not in self._parent:
            self._parent[item] = item
            self._rank[item] = 0

    def find(self, item):
        root = item
        while self._parent[root] != root:
            root = self._parent[root]
        curr = item
        while self._parent[curr] != root:
            nxt = self._parent[curr]
            self._parent[curr] = root
            curr = nxt
        return root

    def union(self, a, b):
        ra = self.find(a)
        rb = self.find(b)
        if ra == rb:
            return
        if self._rank[ra] < self._rank[rb]:
            ra, rb = rb, ra
        self._parent[rb] = ra
        if self._rank[ra] == self._rank[rb]:
            self._rank[ra] += 1


def _make_lr_vreg(template_vreg, lr_id):
    if is_dataclass(template_vreg):
        field_list = fields(template_vreg)
        field_names = {f.name for f in field_list}
        for candidate in ("id", "index", "num", "number", "reg_id"):
            if candidate in field_names:
                return replace(template_vreg, **{candidate: lr_id})
        for f in field_list:
            if type(getattr(template_vreg, f.name)) is int:
                return replace(template_vreg, **{f.name: lr_id})

    if hasattr(template_vreg, "_replace") and hasattr(template_vreg, "_fields"):
        for candidate in ("id", "index", "num", "number", "reg_id"):
            if candidate in template_vreg._fields:
                return template_vreg._replace(**{candidate: lr_id})
        for name in template_vreg._fields:
            if type(getattr(template_vreg, name)) is int:
                return template_vreg._replace(**{name: lr_id})

    raise TypeError(f"Formato de VReg não suportado: {type(template_vreg)!r}.")


def build_live_ranges(cfg, points):
    if not cfg.blocks:
        return {}

    instructions = cfg.function.instructions
    n = len(instructions)
    dsu = _UnionFind()
    ordered_points = []
    seen_points = set()

    def register(point):
        if point not in seen_points:
            seen_points.add(point)
            ordered_points.append(point)
            dsu.add(point)


    for idx in range(n):
        for vreg in points.before[idx]:
            register((idx, "before", vreg))
        for vreg in points.after[idx]:
            register((idx, "after", vreg))
        for vreg in defs(instructions[idx]):
            register((idx, "after", vreg))


    for idx in range(n):
        instr_defs = set(defs(instructions[idx]))
        passthrough = (points.before[idx] & points.after[idx]) - instr_defs
        for vreg in passthrough:
            dsu.union((idx, "before", vreg), (idx, "after", vreg))


    for block in cfg.blocks.values():
        for idx in range(block.start, block.stop - 1):
            nxt = idx + 1
            for vreg in points.after[idx] & points.before[nxt]:
                dsu.union((idx, "after", vreg), (nxt, "before", vreg))

        last_idx = block.stop - 1
        for succ_id in block.successors:
            first_succ_idx = cfg.blocks[succ_id].start
            for vreg in points.after[last_idx] & points.before[first_succ_idx]:
                dsu.union((last_idx, "after", vreg), (first_succ_idx, "before", vreg))


    root_to_lr = {}
    ranges = {}
    next_lr_id = 0

    for point in ordered_points:
        root = dsu.find(point)
        if root not in root_to_lr:
            root_to_lr[root] = _make_lr_vreg(point[2], next_lr_id)
            next_lr_id += 1
        ranges[point] = root_to_lr[root]

    return ranges