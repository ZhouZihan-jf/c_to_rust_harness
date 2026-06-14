#!/usr/bin/env bash
# c_to_rust_harness demo
# Requires: pip install -e .  (install CLI first)
set -e

cd "$(dirname "$0")"

echo "=== Step 1: Analyze a C++ project ==="
c2r analyze tests/fixtures/sample-cpp-project -o analysis.json

echo "=== Step 2: Translate (AI agent task) ==="
echo "AI agent reads: skill/references/templates/trait_from_class.txt"
echo "Then translates src/engine.hpp into Rust"

echo "=== Step 3: Verify ==="
echo "c2r verify <rust-project> --phase core -o report.json"

echo "=== Step 4: Self-Repair ==="
echo "c2r self-repair --report report.json --skill-dir skill/ --lessons lessons.md"

echo ""
echo "Demo complete. See analysis.json for sample output."
