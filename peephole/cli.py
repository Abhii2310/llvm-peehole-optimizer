"""
CLI to run the peephole transforms on .ll files.

Usage:
  python3 -m peephole.cli path/to/file.ll [...]
  python3 -m peephole.cli -i path/to/file.ll   # overwrite input files
"""
from pathlib import Path
import argparse
from peephole.transform import apply_simple_rules

def process_file(path: Path, inplace: bool = False) -> int:
    txt = path.read_text()
    new_txt, changes = apply_simple_rules(txt)
    if inplace:
        path.write_text(new_txt)
        print(f"[written] {path} (edits: {changes})")
    else:
        out = path.with_suffix(path.suffix + '.opt.ll')
        out.write_text(new_txt)
        print(f"[written] {out} (edits: {changes})")
    return changes

def main():
    parser = argparse.ArgumentParser(description="Run simple peephole text transforms on LLVM .ll files")
    parser.add_argument("files", nargs="+", help=".ll files to process")
    parser.add_argument("-i", "--inplace", action="store_true", help="overwrite input files")
    args = parser.parse_args()

    total = 0
    for f in args.files:
        p = Path(f)
        if not p.exists():
            print(f"[skip] {f} (not found)")
            continue
        try:
            changes = process_file(p, inplace=args.inplace)
            total += changes
        except Exception as e:
            print(f"[error] {f}: {e}")

    print(f"Total edits made: {total}")

if __name__ == "__main__":
    main()
