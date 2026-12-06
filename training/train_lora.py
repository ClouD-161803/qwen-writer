#!/usr/bin/env python3
"""LoRA fine-tune of Qwen3.8-27B on the qwen-writer dataset.

The script trains 16-bit LoRA on one 80 GB GPU, with the loss on the
assistant tokens only. The chat template of the tokenizer is the single
source of the sample format, with thinking disabled through the
enable_thinking switch of the Qwen3.8 template. In smoke mode the script
loads the model, attaches the adapter, prints the matched modules per layer
type, runs a few steps, and reports the memory. The layer types matter per
decision D16: of the 64 layers, 48 are Gated DeltaNet and 16 are full
attention, and the seven module names are matched per layer type. The
measurements feed the LoRA-versus-QLoRA choice and the rank. The full run
saves the adapter only, since the adapter is the source of truth and the
merged weights are a build artifact.
"""

import argparse
import json
import os
import sys

import torch
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    Trainer,
    TrainingArguments,
)

MODEL_ID = "Qwen/Qwen3.8-27B"
# The seven standard names cover the 16 full-attention layers. The 48
# Gated DeltaNet layers name their projections differently, hence the five
# extra suffixes, which Claudio approved for the full run on 2026-12-06.
# The tiny conv1d of the DeltaNet layers stays out.
TARGET_MODULES = [
    "q_proj",
    "k_proj",
    "v_proj",
    "o_proj",
    "gate_proj",
    "up_proj",
    "down_proj",
    "in_proj_qkv",
    "in_proj_z",
    "in_proj_b",
    "in_proj_a",
    "out_proj",
]


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--model", default=MODEL_ID)
    parser.add_argument("--rank", type=int, default=8)
    parser.add_argument("--dropout", type=float, default=0.05)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--epochs", type=float, default=1.0)
    parser.add_argument("--batch", type=int, default=1)
    parser.add_argument("--accum", type=int, default=8)
    parser.add_argument("--out", default="out/adapter")
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--cache", default=None)
    parser.add_argument(
        "--skip-kinds",
        default="",
        help="comma-separated sample kinds left out of the train split, never of validation",
    )
    return parser.parse_args()


def load_tokenizer(model_id):
    """Returns the tokenizer and the thinking switch it supports."""
    tokenizer = AutoTokenizer.from_pretrained(model_id)
    messages = [
        {"role": "system", "content": "s"},
        {"role": "user", "content": "u"},
        {"role": "assistant", "content": "a"},
    ]
    try:
        tokenizer.apply_chat_template(messages, tokenize=False, enable_thinking=False)
        return tokenizer, {"enable_thinking": False}
    except TypeError:
        return tokenizer, {}


def encode_sample(tokenizer, template_kwargs, sample, max_length=8192):
    """Returns the input ids with the loss masked to the assistant tokens."""
    prefix_messages = [
        {"role": "system", "content": sample["system"]},
        {"role": "user", "content": sample["user"]},
    ]
    full_messages = prefix_messages + [
        {"role": "assistant", "content": sample["assistant"]}
    ]
    prefix = tokenizer.apply_chat_template(
        prefix_messages, tokenize=False, **template_kwargs
    )
    full = tokenizer.apply_chat_template(
        full_messages, tokenize=False, **template_kwargs
    )
    prefix_ids = tokenizer(prefix, add_special_tokens=False)["input_ids"]
    full_ids = tokenizer(full, add_special_tokens=False)["input_ids"]
    labels = list(full_ids)
    for i in range(min(len(prefix_ids), len(labels))):
        labels[i] = -100
    return {"input_ids": full_ids[:max_length], "labels": labels[:max_length]}


def load_samples(data_dir, kind):
    path = os.path.join(data_dir, f"samples-{kind}.jsonl")
    with open(path) as handle:
        return [json.loads(line) for line in handle]


class Collator:
    """Pads a batch and masks the padding in the labels."""

    def __init__(self, pad_id):
        self.pad_id = pad_id

    def __call__(self, batch):
        length = max(len(item["input_ids"]) for item in batch)
        input_ids, labels, attention_mask = [], [], []
        for item in batch:
            pad = length - len(item["input_ids"])
            input_ids.append(item["input_ids"] + [self.pad_id] * pad)
            labels.append(item["labels"] + [-100] * pad)
            attention_mask.append([1] * len(item["input_ids"]) + [0] * pad)
        return {
            "input_ids": torch.tensor(input_ids),
            "labels": torch.tensor(labels),
            "attention_mask": torch.tensor(attention_mask),
        }


def report_modules(model, peft_model):
    """Prints the LoRA coverage per layer type, per decision D16."""
    import torch.nn as nn

    trainable = 0
    for name, param in peft_model.named_parameters():
        if param.requires_grad:
            trainable += param.numel()
    per_type = {}
    layers = model.get_decoder().layers
    for index, layer in enumerate(layers):
        submodules = [n for n, _ in layer.named_modules()]
        has_full = any("self_attn" in n for n in submodules)
        kind = "full-attention" if has_full else "linear-attention"
        hits = [
            n.split(".")[-1]
            for n, module in layer.named_modules()
            if n.split(".")[-1] in TARGET_MODULES and hasattr(module, "base_layer")
        ]
        entry = per_type.setdefault(
            kind, {"layers": 0, "matched": 0, "names": {}, "example": None}
        )
        entry["layers"] += 1
        entry["matched"] += len(hits)
        for name in hits:
            entry["names"][name] = entry["names"].get(name, 0) + 1
        if entry["example"] is None:
            entry["example"] = [
                f"{n} ({type(m).__name__})"
                for n, m in layer.named_modules()
                if isinstance(m, (nn.Linear, nn.Conv1d, nn.Conv2d))
            ]
    print(f"trainable parameters: {trainable / 1e6:.1f} million")
    components = {}
    for name, module in peft_model.named_modules():
        if getattr(module, "base_layer", None) is None:
            continue
        parts = name.split(".")
        while parts and parts[0] in ("base_model", "model"):
            parts = parts[1:]
        key = ".".join(parts[:2]) or "root"
        components[key] = components.get(key, 0) + 1
    for key, count in sorted(components.items()):
        print(f"wrapped under {key}: {count} modules")
    for kind, entry in sorted(per_type.items()):
        names = ", ".join(f"{k} x{v}" for k, v in sorted(entry["names"].items()))
        print(
            f"{kind}: {entry['layers']} layers, {entry['matched']} matched modules "
            f"of at most {entry['layers'] * len(TARGET_MODULES)}"
        )
        print(f"  matched names: {names or 'none'}")
        print(f"  leaf modules: {', '.join(entry['example'])}")


def main():
    args = parse_args()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"torch {torch.__version__}, device {device}")
    if device == "cuda":
        print(torch.cuda.get_device_name(0), flush=True)

    tokenizer, template_kwargs = load_tokenizer(args.model)
    print(f"thinking switch: {template_kwargs}", flush=True)

    load_kwargs = {"dtype": torch.bfloat16}
    if args.cache:
        load_kwargs["cache_dir"] = args.cache
    try:
        model = AutoModelForCausalLM.from_pretrained(args.model, **load_kwargs)
    except ValueError as error:
        print(f"AutoModelForCausalLM failed ({error}), trying the multimodal class")
        from transformers import AutoModelForImageTextToText

        model = AutoModelForImageTextToText.from_pretrained(args.model, **load_kwargs)
    model.config.use_cache = False
    model.gradient_checkpointing_enable()
    model.enable_input_require_grads()

    from peft import LoraConfig, get_peft_model

    lora = LoraConfig(
        task_type="CAUSAL_LM",
        r=args.rank,
        lora_dropout=args.dropout,
        target_modules=TARGET_MODULES,
        bias="none",
    )
    peft_model = get_peft_model(model, lora)
    report_modules(model, peft_model)

    if args.smoke:
        samples = load_samples(args.data_dir, "train")[:3]
        encoded = [encode_sample(tokenizer, template_kwargs, s) for s in samples]
        collator = Collator(tokenizer.pad_token_id or 0)
        peft_model.to(device)
        peft_model.train()
        optimizer = torch.optim.AdamW(
            [p for p in peft_model.parameters() if p.requires_grad], lr=args.lr
        )
        for step in range(3):
            batch = collator([encoded[step % len(encoded)]])
            batch = {k: v.to(device) for k, v in batch.items()}
            loss = peft_model(**batch).loss
            loss.backward()
            optimizer.step()
            optimizer.zero_grad()
            print(f"smoke step {step}: loss {loss.item():.4f}", flush=True)
        reserved = torch.cuda.max_memory_reserved() / 2**30
        allocated = torch.cuda.max_memory_allocated() / 2**30
        print(f"peak memory: {allocated:.1f} GiB allocated, {reserved:.1f} GiB reserved")
        print("smoke run complete")
        return 0

    skipped = set(filter(None, args.skip_kinds.split(",")))
    train_encoded = [
        encode_sample(tokenizer, template_kwargs, s)
        for s in load_samples(args.data_dir, "train")
        if s["meta"]["kind"] not in skipped
    ]
    print(f"{len(train_encoded)} train samples, without {sorted(skipped)}", flush=True)
    val_encoded = [
        encode_sample(tokenizer, template_kwargs, s)
        for s in load_samples(args.data_dir, "validation")
    ]
    from datasets import Dataset

    train_set = Dataset.from_list(train_encoded)
    val_set = Dataset.from_list(val_encoded)
    pad_id = tokenizer.pad_token_id or 0

    run_name = "qwen-writer"
    training_args = TrainingArguments(
        output_dir=args.out,
        per_device_train_batch_size=args.batch,
        gradient_accumulation_steps=args.accum,
        per_device_eval_batch_size=args.batch,
        num_train_epochs=args.epochs,
        learning_rate=args.lr,
        lr_scheduler_type="cosine",
        warmup_steps=0.05,
        bf16=True,
        logging_steps=5,
        eval_strategy="steps",
        eval_steps=20,
        save_strategy="steps",
        save_steps=20,
        save_total_limit=2,
        load_best_model_at_end=True,
        metric_for_best_model="eval_loss",
        greater_is_better=False,
        report_to=[],
        run_name=run_name,
        gradient_checkpointing=True,
        remove_unused_columns=False,
        dataloader_num_workers=2,
    )
    trainer = Trainer(
        model=peft_model,
        args=training_args,
        train_dataset=train_set,
        eval_dataset=val_set,
        data_collator=Collator(pad_id),
    )
    trainer.train()
    peft_model.save_pretrained(args.out)
    history = [
        {k: v for k, v in log.items() if k in ("loss", "eval_loss", "step", "epoch")}
        for log in trainer.state.log_history
    ]
    with open(os.path.join(args.out, "loss-curve.json"), "w") as handle:
        json.dump(history, handle, indent=2)
    print(f"adapter and loss curve saved under {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
