#!/bin/zsh
# Runs the whole rating of the human bar in order: the control, the tuned
# model, the judge, the rewrite test, and the blind pairs. Every stage resumes where it
# stopped, so a re-run after an interruption is cheap. The first argument is
# the name of the outputs of the tuned model and the second its Ollama tag,
# "tuned" and qwen-writer:27b by default.
set -e
name=${1:-tuned}
model=${2:-qwen-writer:27b}
cd /Users/claudiovestini/git/qwen-writer
echo "== control $(date)"
./bin/rating_run.py control qwen3.8:27b-q4_K_M --control
echo "== $name $(date)"
./bin/rating_run.py $name $model
echo "== judge $(date)"
./bin/rating_judge.py $name
echo "== rewrite $(date)"
./bin/rating_rewrite.py $name $model
echo "== pairs $(date)"
./bin/rating_pairs.py $model
echo "== done $(date)"
