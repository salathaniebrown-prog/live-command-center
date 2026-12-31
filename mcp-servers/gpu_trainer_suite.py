import hashlib, json, os, shutil, sys, time
from pathlib import Path

def run_remote_suite(manifest_path: str = "elite_models_manifest.json", corpus_path: str = "train.jsonl", out_dir: str = "trained_adapters"):
    import torch
    from datasets import load_dataset
    from unsloth import FastLanguageModel
    from trl import SFTTrainer
    from transformers import TrainingArguments

    manifest = json.loads(Path(manifest_path).read_text())
    ds = load_dataset("json", data_files=corpus_path, split="train")
    def fmt(row):
        return {"text": f"### Instruction:\n{row['instruction']}\n\n### Input:\n{row['input']}\n\n### Response:\n{row['output']}"}
    ds = ds.map(fmt)

    out_root = Path(out_dir)
    out_root.mkdir(parents=True, exist_ok=True)
    results = {}

    for key, cfg in manifest["models"].items():
        repo = cfg["hf_repo"]
        model, tokenizer = FastLanguageModel.from_pretrained(
            model_name=repo, max_seq_length=2048, dtype=None, load_in_4bit=True
        )
        model = FastLanguageModel.get_peft_model(
            model, r=cfg["lora_r"], target_modules=cfg["target_modules"],
            lora_alpha=16, lora_dropout=0, bias="none", use_gradient_checkpointing="unsloth"
        )
        trainer = SFTTrainer(
            model=model, tokenizer=tokenizer, train_dataset=ds, dataset_text_field="text",
            max_seq_length=2048,
            args=TrainingArguments(
                per_device_train_batch_size=2, gradient_accumulation_steps=4,
                warmup_steps=5, max_steps=60, learning_rate=2e-4,
                fp16=not torch.cuda.is_bf16_supported(), bf16=torch.cuda.is_bf16_supported(),
                logging_steps=10, output_dir=f"tmp_{key}", optim="adamw_8bit"
            ),
        )
        trainer.train()
        adapter_dir = out_root / f"{key}_lora"
        model.save_pretrained(str(adapter_dir))
        tokenizer.save_pretrained(str(adapter_dir))

        # Purge temp checkpoints & HF cache so remote GPU disk never fills up
        shutil.rmtree(f"tmp_{key}", ignore_errors=True)
        hf_cache = Path.home() / ".cache/huggingface/hub"
        if hf_cache.exists():
            shutil.rmtree(hf_cache, ignore_errors=True)

        w_file = adapter_dir / "adapter_model.safetensors"
        sha = hashlib.sha256(w_file.read_bytes()).hexdigest() if w_file.exists() else ""
        results[key] = {"repo": repo, "adapter_dir": str(adapter_dir), "sha256": sha[:16], "epoch": int(time.time())}

    Path(out_root / "suite_receipt.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps({"ok": True, "trained": list(results.keys())}, indent=2))

if __name__ == "__main__":
    run_remote_suite()
