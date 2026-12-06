#!/bin/bash
# Runs on the della login node, which reaches the internet: the compute
# nodes resolve no outside names. Builds deps/venv once and fills the
# huggingface cache with the model once. The job scripts only consume them.
set -e
BASE=/scratch/gpfs/RYNE/cv0984/agent/qwen-writer
export HF_HOME=$BASE/deps/hf
module load anaconda3/2026.7
if [ ! -d "$BASE/deps/venv" ]; then
    python -m venv "$BASE/deps/venv"
fi
source "$BASE/deps/venv/bin/activate"
pip install -q --upgrade pip
pip install -q torch transformers peft accelerate datasets huggingface_hub flash-linear-attention
python - <<'EOF'
import torch, transformers, peft
print("torch", torch.__version__)
print("transformers", transformers.__version__, "peft", peft.__version__)
EOF
hf download Qwen/Qwen3.8-27B
echo "environment and model ready"
