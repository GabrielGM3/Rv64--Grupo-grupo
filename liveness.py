"""Análises de vivacidade por bloco (ponto fixo) e por instrução."""
from backend_api import InstructionLiveness, Liveness
from ir import defs, uses


def solve_liveness(cfg):
    if not cfg.blocks:
        return Liveness(live_in={}, live_out={})

    instructions = cfg.function.instructions
    block_use = {}
    block_def = {}

    for block_id, block in cfg.blocks.items():
        use_set = set()
        def_set = set()
        for instr in instructions[block.start:block.stop]:
            for vreg in uses(instr):
                if vreg not in def_set:
                    use_set.add(vreg)
            for vreg in defs(instr):
                def_set.add(vreg)
        block_use[block_id] = use_set
        block_def[block_id] = def_set

    live_in = {block_id: set() for block_id in cfg.blocks}
    live_out = {block_id: set() for block_id in cfg.blocks}

    visit_order = sorted(cfg.blocks.keys(), reverse=True)
    changed = True
    while changed:
        changed = False
        for block_id in visit_order:
            block = cfg.blocks[block_id]
            new_out = set()
            for succ_id in block.successors:
                new_out.update(live_in[succ_id])
            new_in = block_use[block_id] | (new_out - block_def[block_id])

            if new_out != live_out[block_id] or new_in != live_in[block_id]:
                live_out[block_id] = new_out
                live_in[block_id] = new_in
                changed = True

    return Liveness(live_in=live_in, live_out=live_out)


def solve_instruction_liveness(cfg, liveness):
    """Retorna os conjuntos de vivacidade antes e depois de cada instrução."""
    before = {}
    after = {}

    if not cfg.blocks:
        return InstructionLiveness(before=before, after=after)

    instructions = cfg.function.instructions
    for block_id, block in cfg.blocks.items():
        live = set(liveness.live_out[block_id])
        for idx in range(block.stop - 1, block.start - 1, -1):
            after[idx] = set(live)
            instr = instructions[idx]
            instr_uses = set(uses(instr))
            instr_defs = set(defs(instr))
            live = instr_uses | (live - instr_defs)
            before[idx] = set(live)

    return InstructionLiveness(before=before, after=after)