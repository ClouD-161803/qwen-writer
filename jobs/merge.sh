#!/bin/bash
#SBATCH --job-name=qw-merge
#SBATCH --output=/scratch/gpfs/RYNE/cv0984/agent/qwen-writer/jobs/%x_%j.out
#SBATCH --error=/scratch/gpfs/RYNE/cv0984/agent/qwen-writer/jobs/%x_%j.err
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=160G
#SBATCH --time=03:00:00

# Merges the adapter into the base weights and builds the GGUF files. The
# adapter stays the source of truth, and the merged weights are a build
# artifact for serving and publishing. llama.cpp is cloned once into deps
# and built for the CPU, which is enough for the conversion and the
# quantization.
set -e
BASE=/scratch/gpfs/RYNE/cv0984/agent/qwen-writer
export HF_HOME=$BASE/deps/hf
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
SNAP=$(ls -d "$BASE"/deps/hf/hub/models--Qwen--Qwen3.8-27B/snapshots/*/ | head -n 1)
module load anaconda3/2026.7
source "$BASE/deps/venv/bin/activate"
pip install -q gguf

if [ ! -d "$BASE/deps/llama.cpp" ]; then
    git clone --depth 1 https://github.com/ggml-org/llama.cpp "$BASE/deps/llama.cpp"
fi
if [ ! -x "$BASE/deps/llama.cpp/build/bin/llama-quantize" ]; then
    cmake -S "$BASE/deps/llama.cpp" -B "$BASE/deps/llama.cpp/build" \
        -DGGML_NATIVE=ON -DLLAMA_BUILD_SERVER=OFF -DLLAMA_CURL=OFF
    cmake --build "$BASE/deps/llama.cpp/build" --config Release -j8
fi

python "$BASE/src/qwen-writer/training/merge_lora.py" \
    --model "$SNAP" --adapter "$BASE/out/adapter" --out "$BASE/out/merged" \
    --cache "$BASE/deps/hf"

python "$BASE/deps/llama.cpp/convert_hf_to_gguf.py" \
    "$BASE/out/merged" --outfile "$BASE/out/merged-f16.gguf" --outtype f16

"$BASE/deps/llama.cpp/build/bin/llama-quantize" \
    "$BASE/out/merged-f16.gguf" "$BASE/out/qwen-writer-27b-q4_k_m.gguf" Q4_K_M
"$BASE/deps/llama.cpp/build/bin/llama-quantize" \
    "$BASE/out/merged-f16.gguf" "$BASE/out/qwen-writer-27b-q6_k.gguf" Q6_K
ls -lh "$BASE/out"
echo "merge and quantization complete"
