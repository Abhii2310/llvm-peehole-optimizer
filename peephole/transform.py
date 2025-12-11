"""
peephole.transform
------------------
Simple, safe text-based peephole rewrites for LLVM IR (.ll) files.

This module intentionally keeps transforms simple and safe for demo use:
 - Replaces multiplication by a positive power-of-two constant with a left shift (shl).
 - Removes trivial "add X, 0" by replacing RHS with the operand textually (for demo).
 - Removes trivial "mul X, 1" similarly.
 - Trivially folds constant add when both operands are integer literals (demo only).

Notes:
 - This is a text-based transformer (not an LLVM IR AST). It is designed for
   readable demo IR files (like tests/sample.ll). For production-level changes,
   use LLVM APIs or a proper parser.
"""

import re
from typing import Tuple

# Patterns designed for simple demo IR lines such as:
#   %r = mul i32 %x, 8
#   %r = mul i32 8, %x
#   %r = add i32 %a, 0
#   %r = add i32 3, 4
_INSTR_RE = re.compile(
    r'^\s*(?P<lhs>%[\w\.\-]+)\s*=\s*'
    r'(?P<opcode>add|mul|shl)\s+'
    r'(?P<type>i\d+)\s+'
    r'(?P<op1>[%@]?[A-Za-z0-9_\.\-]+)\s*,\s*(?P<op2>[%@]?[A-Za-z0-9_\.\-]+)'
    r'\s*(?:;.*)?$'
)

_INT_RE = re.compile(r'^-?\d+$')

def _is_int(tok: str) -> bool:
    return bool(_INT_RE.match(tok))

def _is_power_of_two(n: int) -> bool:
    return n > 0 and (n & (n - 1)) == 0

def _log2(n: int) -> int:
    # n is positive power of two
    return n.bit_length() - 1

def apply_simple_rules(ir_text: str) -> Tuple[str, int]:
    """
    Apply transforms to the IR text.

    Returns:
      (new_ir_text, changes_count)

    The function operates line-by-line and only modifies lines that match the
    simple instruction pattern above. It is safe (won't throw) for arbitrary text.
    """
    out_lines = []
    changes = 0

    for line in ir_text.splitlines():
        m = _INSTR_RE.match(line)
        if not m:
            out_lines.append(line)
            continue

        lhs = m.group('lhs')
        opcode = m.group('opcode')
        typ = m.group('type')
        op1 = m.group('op1')
        op2 = m.group('op2')

        # RULE 1: mul by positive power-of-two -> shl
        if opcode == 'mul':
            # case: var, const
            if _is_int(op2):
                val = int(op2)
                if val > 0 and _is_power_of_two(val):
                    shift = _log2(val)
                    new_line = f"{lhs} = shl {typ} {op1}, {shift}"
                    out_lines.append(new_line)
                    changes += 1
                    continue
            # case: const, var
            if _is_int(op1):
                val = int(op1)
                if val > 0 and _is_power_of_two(val):
                    shift = _log2(val)
                    # put var as operand1
                    new_line = f"{lhs} = shl {typ} {op2}, {shift}"
                    out_lines.append(new_line)
                    changes += 1
                    continue

            # mul by 1 -> replace by operand (demo textual transform)
            if (_is_int(op1) and int(op1) == 1) and not _is_int(op2):
                new_line = f"{lhs} = {op2}"
                out_lines.append(new_line)
                changes += 1
                continue
            if (_is_int(op2) and int(op2) == 1) and not _is_int(op1):
                new_line = f"{lhs} = {op1}"
                out_lines.append(new_line)
                changes += 1
                continue

        # RULE 2: add X, 0 -> replace RHS with operand X (demo textual transform)
        if opcode == 'add':
            if _is_int(op2) and int(op2) == 0 and not _is_int(op1):
                new_line = f"{lhs} = {op1}"
                out_lines.append(new_line)
                changes += 1
                continue
            if _is_int(op1) and int(op1) == 0 and not _is_int(op2):
                new_line = f"{lhs} = {op2}"
                out_lines.append(new_line)
                changes += 1
                continue

            # RULE 3: constant fold add when both are integer literals
            if _is_int(op1) and _is_int(op2):
                s = int(op1) + int(op2)
                new_line = f"{lhs} = {s}"
                out_lines.append(new_line)
                changes += 1
                continue

        # If no rule matched, keep original line
        out_lines.append(line)

    return ("\n".join(out_lines) + ("\n" if ir_text.endswith("\n") else "")), changes
