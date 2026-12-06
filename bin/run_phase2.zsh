#!/bin/zsh
# Runs the whole phase 2 pipeline in order, logging each stage. Every stage
# resumes where it stopped, so a re-run after an interruption is cheap.
set -e
cd /Users/claudiovestini/git/qwen-writer
echo "== facts $(date)"
./bin/extract_facts.py
echo "== destyle $(date)"
./bin/destyle.py
echo "== self_replay $(date)"
./bin/self_replay.py
echo "== chat_sample $(date)"
./bin/chat_sample.py
echo "== build $(date)"
./bin/build_dataset.py
echo "== done $(date)"
