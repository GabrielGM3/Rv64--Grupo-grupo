"""Parte a implementar pelo grupo. Consulte ENUNCIADO.pdf."""
from backend_api import REGISTERS, CFG, BasicBlock, Liveness

def allocate(graph, registers=REGISTERS, *, trace=None):
    if not graph:
        return {}

    palette = list(registers)
    k = len(palette)

    working = {
        node: {nbr for nbr in neighbors if nbr != node and nbr in graph}
        for node, neighbors in graph.items()
    }

    stack = []

    # Simplify
    while working:
        chosen = None
        is_potential_spill = False

        for node, neighbors in working.items():
            if len(neighbors) < k:
                chosen = node
                break

        if chosen is None:
            chosen = max(working, key=lambda node: len(working[node]))
            is_potential_spill = True

        neighbors = working.pop(chosen)
        for nbr in neighbors:
            working[nbr].discard(chosen)

        stack.append(chosen)
        if trace is not None:
            trace.append((chosen, is_potential_spill))

    # Select
    allocation = {}
    while stack:
        node = stack.pop()
        used_regs = {
            allocation[nbr]
            for nbr in graph[node]
            if nbr in allocation and allocation[nbr] is not None
        }

        assigned = None
        for reg in palette:
            if reg not in used_regs:
                assigned = reg
                break

        allocation[node] = assigned

    return allocation
