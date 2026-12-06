#!/bin/zsh
# Runs the whole rating of the human bar in order: the control, the tuned
# model, the judge, and the blind pairs. Every stage resumes where it
# stopped, so a re-run after an interruption is cheap.
set -e
cd /Users/claudiovestini/git/qwen-writer
echo "== control $(date)"
./bin/rating_run.py control qwen3.8:27b-q4_K_M --control
echo "== tuned $(date)"
./bin/rating_run.py tuned qwen-writer:27b
echo "== judge $(date)"
./bin/rating_judge.py
echo "== pairs $(date)"
./bin/rating_pairs.py
echo "== done $(date)"
