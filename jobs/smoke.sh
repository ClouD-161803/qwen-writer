#!/bin/bash
#SBATCH --job-name=qw-smoke
#SBATCH --output=/scratch/gpfs/RYNE/cv0984/agent/qwen-writer/jobs/%x_%j.out
#SBATCH --error=/scratch/gpfs/RYNE/cv0984/agent/qwen-writer/jobs/%x_%j.err
#SBATCH --partition=gpu
#SBATCH --qos=gpu-test
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --gres=gpu:1
#SBATCH --time=00:59:00

# Smoke run on one GPU: builds the environment once, loads Qwen3.8-27B in
# 16-bit, attaches the LoRA adapter, prints the matched modules per layer
# type, runs three steps, and reports the peak memory. The numbers feed the
# LoRA-versus-QLoRA choice and the rank of the hand-back.
set -e
BASE=/scratch/gpfs/RYNE/cv0984/agent/qwen-writer
export HF_HOME=$BASE/deps/hf
export TOKENIZERS_PARALLELISM=false
module load anaconda3/2026.7
if [ ! -d "$BASE/deps/venv" ]; then
    python -m venv "$BASE/deps/venv"
fi
source "$BASE/deps/venv/bin/activate"
pip install -q --upgrade pip
pip install -q torch transformers peft accelerate datasets huggingface_hub flash-linear-attention
python - <<'EOF'
import torch, transformers, peft
print("torch", torch.__version__, "cuda", torch.version.cuda)
print("transformers", transformers.__version__, "peft", peft.__version__)
EOF
nvidia-smi
cd "$BASE/src/qwen-writer"
python training/train_lora.py --data-dir "$BASE/in/data" --cache "$BASE/deps/hf" --smoke
