# qwen-writer

I am fine-tuning Qwen3.8-27B on my own writing, so that its output reads like mine. The base model is Apache 2.0, so the adapter and the merged weights can be published. They go to Hugging Face, together with the Ollama Modelfile of the served model `qwen-writer:27b`.

In this repository are the curation scripts for the training corpus, the LoRA training configuration for Princeton's Della cluster, and the blind-judge evaluation harness. The corpus is my own writing. It stays private, and only curation code and aggregate statistics are published.

Install the writing skill with `npx skills add ClouD-161803/qwen-writer`.
