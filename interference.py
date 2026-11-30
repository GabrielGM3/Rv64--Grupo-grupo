"""Construção do grafo de interferência a partir dos LRs globais."""
from ir import defs, uses

def _is_move(instr):
    return any(cls.__name__ == "Move" for cls in type(instr).__mro__)


def _move_source(instr):
    for attr in ("src", "source", "rs", "rhs"):
        if hasattr(instr, attr):
            return getattr(instr, attr)
    instr_uses = list(uses(instr))
    return instr_uses[0] if len(instr_uses) == 1 else None


def build_interference(cfg, points, ranges):
    graph = {lr: set() for lr in set(ranges.values())}

    def add_edge(u, v):
        if u != v:
            graph[u].add(v)
            graph[v].add(u)

    if not cfg.blocks:
        return graph

    if cfg.entry is not None:
        entry_idx = cfg.blocks[cfg.entry].start
        entry_lrs = [
            ranges[(entry_idx, "before", vreg)]
            for vreg in points.before[entry_idx]
        ]
        for i in range(len(entry_lrs)):
            for j in range(i + 1, len(entry_lrs)):
                add_edge(entry_lrs[i], entry_lrs[j])

    instructions = cfg.function.instructions
    for idx, instr in enumerate(instructions):
        instr_defs = defs(instr)
        if not instr_defs:
            continue

        excluded_lr = None
        if _is_move(instr):
            src_vreg = _move_source(instr)
            if src_vreg is not None and (idx, "before", src_vreg) in ranges:
                excluded_lr = ranges[(idx, "before", src_vreg)]

        live_after_lrs = [
            ranges[(idx, "after", vreg)]
            for vreg in points.after[idx]
        ]

        for def_vreg in instr_defs:
            def_lr = ranges[(idx, "after", def_vreg)]
            for other_lr in live_after_lrs:
                if other_lr != def_lr and other_lr != excluded_lr:
                    add_edge(def_lr, other_lr)

    return graph