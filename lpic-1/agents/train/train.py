"""Trains a small adapter (LoRA) for Qwen3 on this computer's card, from the GGUF file that already serves it.

It runs in the container of the Containerfile beside it, without network: `agents/train/run` starts it.

    train.py <base.gguf> <dataset folder> <output folder> [--epochs 3]

The base is quantized to 4 bits (NF4), and all computing is in fp32: half precision is said to hang this
family of cards. The result is adapter.gguf, which llama.cpp's server loads with --lora, and run.json,
which says how to repeat the run.
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import json
import math
import random
import shutil
import threading
import time
from pathlib import Path

import gguf
import torch
from gguf.quants import dequantize
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from safetensors.torch import save_file
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, Qwen3Config

# GGUF's name of a tensor, and that of transformers.
NAMES = {
    "attn_q": "self_attn.q_proj", "attn_k": "self_attn.k_proj", "attn_v": "self_attn.v_proj", "attn_output": "self_attn.o_proj",
    "attn_q_norm": "self_attn.q_norm", "attn_k_norm": "self_attn.k_norm", "attn_norm": "input_layernorm",
    "ffn_gate": "mlp.gate_proj", "ffn_down": "mlp.down_proj", "ffn_up": "mlp.up_proj", "ffn_norm": "post_attention_layernorm",
}
OUTSIDE = {"token_embd.weight": "model.embed_tokens.weight", "output_norm.weight": "model.norm.weight", "output.weight": "lm_head.weight"}
# What Qwen3's own template makes of a question and an answer without thinking.
ASKED = "<|im_start|>user\n{}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
SAID = "{}<|im_end|>"


def unpack(base, place) -> None:
    """The weights of a GGUF file as transformers reads them, layer by layer: all of them at once need 32 GB."""
    reader = gguf.GGUFReader(base)

    def field(name):
        return reader.fields[f"qwen3.{name}"].contents()

    shape = {tensor.name: tensor.shape for tensor in reader.tensors}
    Qwen3Config(
        vocab_size=int(shape["token_embd.weight"][1]), hidden_size=field("embedding_length"), intermediate_size=field("feed_forward_length"),
        num_hidden_layers=field("block_count"), num_attention_heads=field("attention.head_count"),
        num_key_value_heads=field("attention.head_count_kv"), head_dim=field("attention.key_length"),
        max_position_embeddings=field("context_length"), rms_norm_eps=field("attention.layer_norm_rms_epsilon"),
        rope_theta=field("rope.freq_base"), tie_word_embeddings="output.weight" not in shape, architectures=["Qwen3ForCausalLM"],
    ).save_pretrained(place)
    groups, index = {}, {}
    for tensor in reader.tensors:
        block, _, rest = tensor.name.removeprefix("blk.").partition(".") if tensor.name.startswith("blk.") else ("outside", "", "")
        kind = rest.removesuffix(".weight")
        name = OUTSIDE[tensor.name] if block == "outside" else f"model.layers.{block}.{NAMES[kind]}.weight"
        groups.setdefault(block, []).append((name, tensor))
    for block, tensors in groups.items():
        file = f"model-{block}.safetensors"
        weights = {name: torch.from_numpy(dequantize(tensor.data, tensor.tensor_type)).to(torch.float16).contiguous() for name, tensor in tensors}
        save_file(weights, place / file, metadata={"format": "pt"})
        index |= dict.fromkeys(weights, file)
    (place / "model.safetensors.index.json").write_text(json.dumps({"metadata": {}, "weight_map": index}))


def write_adapter(model, alpha, file) -> None:
    """The adapter as llama.cpp reads it: what its convert_lora_to_gguf.py writes for the same layers."""
    writer, back = gguf.GGUFWriter(file, "qwen3"), {there: here for here, there in NAMES.items()}
    writer.add_type(gguf.GGUFType.ADAPTER)
    writer.add_string(gguf.Keys.Adapter.TYPE, "lora")
    writer.add_float32(gguf.Keys.Adapter.LORA_ALPHA, float(alpha))
    for name, weight in model.named_parameters():
        if weight.requires_grad:  # base_model.model.model.layers.7.self_attn.q_proj.lora_A.default.weight
            _, _, inner = name.partition("layers.")
            layer, _, rest = inner.partition(".")
            place, _, side = rest.partition(".lora_")
            writer.add_tensor(f"blk.{layer}.{back[place]}.weight.lora_{side[0].lower()}", weight.detach().float().cpu().numpy())
    writer.write_header_to_file()
    writer.write_kv_data_to_file()
    writer.write_tensors_to_file()
    writer.close()


class Meter:
    """The energy of the card, in watt-hours, from its own sensor once a second."""

    def __init__(self):
        found = [path for path in glob.glob("/sys/class/drm/card*/device/hwmon/hwmon*/power1_average") if Path(path).exists()]
        self.sensor = max(found, key=lambda path: int(Path(path).read_text() or 0), default=None)
        self.wh, self.on = 0.0, True
        threading.Thread(target=self.watch, daemon=True).start()

    def watch(self):
        while self.on and self.sensor:
            self.wh += int(Path(self.sensor).read_text()) / 1e6 / 3600
            time.sleep(1)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("base", type=Path)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--rank", type=int, default=16)
    parser.add_argument("--rate", type=float, default=1e-4)
    parser.add_argument("--batch", type=int, default=8, help="examples for one step; they go through the card one by one")
    parser.add_argument("--longest", type=int, default=1024, help="tokens; a longer example is left out")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--minutes", type=float, default=60, help="stop after this time")
    options = parser.parse_args()
    begin, meter = time.monotonic(), Meter()
    random.seed(options.seed)
    torch.manual_seed(options.seed)
    options.output.mkdir(parents=True, exist_ok=True)

    weights = options.output / "base"
    if not (weights / "model.safetensors.index.json").exists():
        weights.mkdir(exist_ok=True)
        unpack(options.base, weights)
    tokenizer = AutoTokenizer.from_pretrained(options.base.parent, gguf_file=options.base.name)
    print(f"weights after {time.monotonic() - begin:.0f} s", flush=True)
    model = AutoModelForCausalLM.from_pretrained(weights, device_map={"": 0}, dtype=torch.float32, quantization_config=BitsAndBytesConfig(
        load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=torch.float32))
    model = prepare_model_for_kbit_training(model)
    model.config.use_cache = False
    alpha = 2 * options.rank
    model = get_peft_model(model, LoraConfig(r=options.rank, lora_alpha=alpha, lora_dropout=0.05, task_type="CAUSAL_LM", target_modules=[
        "q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]))
    model.print_trainable_parameters()
    learned = [weight for weight in model.parameters() if weight.requires_grad]
    assert all(weight.dtype == torch.float32 for weight in learned)

    examples = []
    for line in (options.dataset / "train.jsonl").read_text().splitlines():
        asked, said = (message["content"] for message in json.loads(line)["messages"])
        before = tokenizer(ASKED.format(asked), add_special_tokens=False)["input_ids"]
        after = tokenizer(SAID.format(said), add_special_tokens=False)["input_ids"]
        if len(before) + len(after) <= options.longest:
            examples.append((before + after, [-100] * len(before) + after))
    random.shuffle(examples)
    held = examples[: max(1, len(examples) // 10)]
    train = examples[len(held):]
    steps = options.epochs * math.ceil(len(train) / options.batch)
    print(f"{len(train)} examples to learn, {len(held)} to watch, {steps} steps, {torch.cuda.max_memory_allocated() / 2**30:.1f} GiB", flush=True)

    def loss_of(example):
        ids, labels = (torch.tensor([part], device=0) for part in example)
        return model(input_ids=ids, attention_mask=torch.ones_like(ids), labels=labels).loss

    @torch.no_grad()
    def watch():
        model.eval()
        found = sum(loss_of(example).item() for example in held) / len(held)
        model.train()
        return found

    optimizer = torch.optim.AdamW(learned, lr=options.rate, weight_decay=0.01)
    schedule = torch.optim.lr_scheduler.LambdaLR(optimizer, lambda step: min(1, (step + 1) / 5) * max(0.05, 1 - step / steps))
    history = [{"step": 0, "watched": watch()}]
    print(history[0], flush=True)
    step = 0
    for _ in range(options.epochs):
        random.shuffle(train)
        for at in range(0, len(train), options.batch):
            batch, total = train[at : at + options.batch], 0.0
            for example in batch:
                loss = loss_of(example) / len(batch)
                loss.backward()
                total += loss.item()
            assert math.isfinite(total), "the loss is not a number"
            torch.nn.utils.clip_grad_norm_(learned, 1.0)
            optimizer.step()
            schedule.step()
            optimizer.zero_grad(set_to_none=True)
            step += 1
            print(f"step {step} of {steps}: loss {total:.3f}, {time.monotonic() - begin:.0f} s", flush=True)
            if time.monotonic() - begin > 60 * options.minutes:
                break
        history.append({"step": step, "watched": watch()})
        print(history[-1], flush=True)
        if time.monotonic() - begin > 60 * options.minutes:
            break

    write_adapter(model, alpha, options.output / "adapter.gguf")
    meter.on = False
    record = json.loads((options.dataset / "manifest.json").read_text())
    (options.output / "run.json").write_text(json.dumps({
        "base": options.base.name, "dataset": record["name"], "dataset_sha256": record["sha256"],
        "adapter_sha256": hashlib.sha256((options.output / "adapter.gguf").read_bytes()).hexdigest(),
        "settings": {key: getattr(options, key) for key in ("epochs", "rank", "rate", "batch", "longest", "seed")} | {"alpha": alpha, "precision": "fp32 on NF4"},
        "learned": len(train), "watched": len(held), "steps": step, "of_steps": steps, "history": history, "minutes": round((time.monotonic() - begin) / 60, 1),
        "watt_hours": round(meter.wh, 1), "most_memory_gib": round(torch.cuda.max_memory_allocated() / 2**30, 1),
        "torch": torch.__version__, "hip": torch.version.hip, "card": torch.cuda.get_device_name(0),
    }, indent=2) + "\n")
    shutil.rmtree(weights)
    print("done", flush=True)


if __name__ == "__main__":
    main()
