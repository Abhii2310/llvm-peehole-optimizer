#!/usr/bin/env bash
# Simple benchmark script: shows line counts and runs the Python pass on the sample.
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SAMPLE="$ROOT/tests/sample.ll"
OUT="$ROOT/tests/sample.ll.opt.ll"

echo "Sample path: $SAMPLE"
echo "Original lines:"
wc -l "$SAMPLE"

# Run python pass
python3 -m peephole.cli "$SAMPLE"

echo "After transform lines:"
wc -l "$OUT"

echo "Show diff (original -> optimized):"
diff -u "$SAMPLE" "$OUT" || true
