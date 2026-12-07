#!/bin/bash
#SBATCH --job-name=qw-train
#SBATCH --output=/scratch/gpfs/RYNE/cv0984/agent/qwen-writer/jobs/%x_%j.out
#SBATCH --error=/scratch/gpfs/RYNE/cv0984/agent/qwen-writer/jobs/%x_%j.err
#SBATCH --qos=gpu-short
#SBATCH --constraint=gpu80
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --gres=gpu:1
#SBATCH --time=02:00:00

# Full 16-bit LoRA run on one 80 GB GPU. RANK and DROPOUT come from the
# hand-back after the smoke run (decision D16), and the defaults are the
# proposal of the skeptic review. LR is 1e-4 and EPOCHS 1 unless set, as
# confirmed at the same hand-back. SKIP_KINDS leaves sample kinds out of the
# train split, so that no passage is seen more than three times (D2) when
# EPOCHS is 3. Set it in the environment of sbatch, since --export splits
# its list on commas. The adapter and the loss curve land in out/adapter$TAG, and
# the merged weights are a later build artifact. TAG is empty for the first
# iteration and "-2" or "-3" for the later ones, whose dataset is read from
# in/data$TAG, so that an iteration never overwrites another.
set -e
BASE=/scratch/gpfs/RYNE/cv0984/agent/qwen-writer
export HF_HOME=$BASE/deps/hf
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export TOKENIZERS_PARALLELISM=false
SNAP=$(ls -d "$BASE"/deps/hf/hub/models--Qwen--Qwen3.8-27B/snapshots/*/ | head -n 1)
module load anaconda3/2026.7
source "$BASE/deps/venv/bin/activate"
nvidia-smi
cd "$BASE/src/qwen-writer"
python training/train_lora.py \
    --model "$SNAP" \
    --data-dir "$BASE/in/data${TAG:-}" \
    --cache "$BASE/deps/hf" \
    --rank "${RANK:-8}" \
    --dropout "${DROPOUT:-0.05}" \
    --lr "${LR:-1e-4}" \
    --epochs "${EPOCHS:-1}" \
    --skip-kinds "${SKIP_KINDS:-}" \
    --out "$BASE/out/adapter${TAG:-}"
