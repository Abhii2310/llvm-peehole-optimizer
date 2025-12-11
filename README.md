LLVM Peephole Optimizer (Python Version)

This project applies small, local optimizations to LLVM IR (.ll) code.
It simplifies instructions by replacing slow or unnecessary patterns with faster, cleaner versions.

✨ Features

Optimize LLVM IR in real time

Simple rules like:
mul x, 8 → shl x, 3
add x, 0 → x
mul x, 1 → x
Constant folding (add 3, 4 → 7)

>Clean Streamlit UI with:

Before/After comparison
Colored diff view
Copy buttons

Download optimized file

📌 How to Run

Install dependencies:
pip install -r requirements.txt


Start the UI:
streamlit run ui/ui.py

📂 Structure
peephole/        → optimization logic
ui/ui.py         → Streamlit interface
tests/sample.ll  → example IR file

🧪 CLI Usage
python3 -m peephole.cli tests/sample.ll

📘 Goal
A simple, visual tool to show how peephole optimizations improve LLVM IR.