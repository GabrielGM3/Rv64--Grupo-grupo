"""Construção do grafo de fluxo de controlo (CFG) sobre pseudoRV64."""
from dataclasses import fields, is_dataclass

from backend_api import BasicBlock, CFG

_BRANCH_CLASS_NAMES = frozenset({
    "Branch",
    "CondBranch",
    "BranchIf",
    "Beq",
    "Bne",
    "Blt",
    "Bge",
    "Bgt",
    "Ble",
    "Bltu",
    "Bgeu",
    "Beqz",
    "Bnez",
    "Blez",
    "Bgez",
    "Bltz",
    "Bgtz",
})

_JUMP_CLASS_NAMES = frozenset({"Jump", "J"})
_RETURN_CLASS_NAMES = frozenset({"Return", "Ret"})
_LABEL_INSTR_CLASS_NAMES = frozenset({"LabelInstr"})
_CALL_CLASS_NAMES = frozenset({"Call"})


def _has_class_name(instr, names):
    return any(cls.__name__ in names for cls in type(instr).__mro__)


def _is_label_obj(value):
    return any(cls.__name__ == "Label" for cls in type(value).__mro__)


def _find_label(instr):
    for attr in ("target", "label", "dst", "dest"):
        if hasattr(instr, attr):
            val = getattr(instr, attr)
            if _is_label_obj(val):
                return val

    if is_dataclass(instr):
        for f in fields(instr):
            val = getattr(instr, f.name)
            if _is_label_obj(val):
                return val

    for val in getattr(instr, "__dict__", {}).values():
        if _is_label_obj(val):
            return val

    return None


def _is_label_instr(instr):
    return _has_class_name(instr, _LABEL_INSTR_CLASS_NAMES)


def _is_jump(instr):
    return _has_class_name(instr, _JUMP_CLASS_NAMES)


def _is_return(instr):
    return _has_class_name(instr, _RETURN_CLASS_NAMES)


def _is_branch(instr):
    if (
        _is_label_instr(instr)
        or _is_jump(instr)
        or _is_return(instr)
        or _has_class_name(instr, _CALL_CLASS_NAMES)
    ):
        return False
    if _has_class_name(instr, _BRANCH_CLASS_NAMES):
        return True
    return _find_label(instr) is not None


def _require_label(instr):
    lbl = _find_label(instr)
    if lbl is not None:
        return lbl
    for attr in ("target", "label"):
        if hasattr(instr, attr):
            return getattr(instr, attr)
    raise AttributeError(f"Não foi possível obter o objeto Label de {instr!r}.")


def build_cfg(function):
    instructions = function.instructions
    n = len(instructions)
    if n == 0:
        return CFG(function=function, blocks={}, entry=None)

    leaders = {0}
    label_to_block = {}

    for idx, instr in enumerate(instructions):
        if _is_label_instr(instr):
            leaders.add(idx)
            label_to_block[_require_label(instr)] = idx
        elif _is_branch(instr) or _is_jump(instr) or _is_return(instr):
            if idx + 1 < n:
                leaders.add(idx + 1)

    sorted_leaders = sorted(leaders)
    blocks = {}

    for pos, start in enumerate(sorted_leaders):
        stop = sorted_leaders[pos + 1] if pos + 1 < len(sorted_leaders) else n
        next_block = sorted_leaders[pos + 1] if pos + 1 < len(sorted_leaders) else None
        last_instr = instructions[stop - 1]

        successors = set()
        if _is_branch(last_instr):
            successors.add(label_to_block[_require_label(last_instr)])
            if next_block is not None:
                successors.add(next_block)
        elif _is_jump(last_instr):
            successors.add(label_to_block[_require_label(last_instr)])
        elif _is_return(last_instr):
            pass
        else:
            if next_block is not None:
                successors.add(next_block)

        blocks[start] = BasicBlock(
            start=start,
            stop=stop,
            predecessors=set(),
            successors=successors,
        )

    for block_id, block in blocks.items():
        for succ_id in block.successors:
            blocks[succ_id].predecessors.add(block_id)

    return CFG(function=function, blocks=blocks, entry=sorted_leaders[0])