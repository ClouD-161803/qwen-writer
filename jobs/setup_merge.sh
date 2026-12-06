#!/bin/bash
# Runs on the della login node, which reaches the internet: the compute
# nodes resolve no outside names. Installs the gguf package once and clones
# and builds llama.cpp once, for the conversion and the quantization of
# jobs/merge.sh.
set -e
BASE=/scratch/gpfs/RYNE/cv0984/agent/qwen-writer
export HF_HOME=$BASE/deps/hf
module load anaconda3/2026.7
source "$BASE/deps/venv/bin/activate"
pip install -q gguf
if [ ! -d "$BASE/deps/llama.cpp" ]; then
    git clone --depth 1 https://github.com/ggml-org/llama.cpp "$BASE/deps/llama.cpp"
fi
if [ ! -x "$BASE/deps/llama.cpp/build/bin/llama-quantize" ]; then
    cmake -S "$BASE/deps/llama.cpp" -B "$BASE/deps/llama.cpp/build" \
        -DGGML_NATIVE=ON -DLLAMA_BUILD_SERVER=OFF -DLLAMA_CURL=OFF
    # only the quantizer is needed on della, and the full build breaks in
    # its test targets
    cmake --build "$BASE/deps/llama.cpp/build" --target llama-quantize -j8
fi
"$BASE/deps/llama.cpp/build/bin/llama-quantize" --version || true
echo "merge build tools ready"
