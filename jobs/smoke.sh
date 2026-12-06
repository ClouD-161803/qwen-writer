#!/bin/bash
#SBATCH --job-name=qw-smoke
#SBATCH --output=/scratch/gpfs/RYNE/cv0984/agent/qwen-writer/jobs/%x_%j.out
#SBATCH --error=/scratch/gpfs/RYNE/cv0984/agent/qwen-writer/jobs/%x_%j.err
#SBATCH --qos=gpu-test
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --gres=gpu:1
#SBATCH --time=00:59:00

# Smoke run on one GPU: loads Qwen3.8-27B in 16-bit, attaches the LoRA
# adapter, prints the matched modules per layer type, runs three steps, and
# reports the peak memory. The numbers feed the LoRA-versus-QLoRA choice and
# the rank of the hand-back. The environment and the model come from
# jobs/setup_env.sh, run on the login node beforehand.
set -e
BASE=/scratch/gpfs/RYNE/cv0984/agent/qwen-writer
export HF_HOME=$BASE/deps/hf
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export TOKENIZERS_PARALLELISM=false
SNAP=$(ls -d "$BASE"/deps/hf/hub/models--Qwen--Qwen3.8-27B/snapshots/*/ | head -n 1)
module load anaconda3/2026.7
source "$BASE/deps/venv/bin/activate"
python - <<'EOF'
import torch, transformers, peft
print("torch", torch.__version__, "cuda", torch.version.cuda)
print("transformers", transformers.__version__, "peft", peft.__version__)
EOF
nvidia-smi
cd "$BASE/src/qwen-writer"
python training/train_lora.py --model "$SNAP" --data-dir "$BASE/in/data" --cache "$BASE/deps/hf" --smoke
