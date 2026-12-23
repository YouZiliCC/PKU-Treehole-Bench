<p align="center">
  <img src="assets/logo.png" width="128" alt="大北树洞 Logo" />
</p>

<h1 align="center">PKU-Treehole-Bench v2.0</h1>

<p align="center">
  <strong>A Multi-Dimensional Benchmark for Campus Forum Language Style, Slang &amp; Classic Memory, Multi-Party Role Boundaries, Bidirectional <code>#tag</code> Authoring, and Multimodal Preservation</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Version-2.0-b71c1c" alt="Version 2.0" />
  <img src="https://img.shields.io/badge/Bench_Items-420_%2B_110_VQA-blue" alt="Items" />
  <img src="https://img.shields.io/badge/Pillars-8_Dimensions-green" alt="8 Pillars" />
  <img src="https://img.shields.io/badge/License-MIT_%2F_CC--BY--NC--4.0-lightgrey" alt="License" />
</p>

---

## Overview

**PKU-Treehole-Bench v2.0** is a self-constructed, fine-grained benchmark designed to evaluate how faithfully language models and vision-language models operate in an anonymous Chinese university forum setting (modeled after Peking University campus forum interaction norms).

Conventional general-purpose benchmarks rarely measure whether a model understands campus slang and classic forum folklore, writes concise non-robotic replies without slipping into assistant-style templates ("AI-ese"), maintains strict third-party speaker boundaries in multi-participant threads, applies `#tag` hashtags selectively only when appropriate, grounds replies in cross-post `#id` citations, or preserves visual understanding while adopting colloquial style. **PKU-Treehole-Bench v2.0** addresses these gaps through **8 structured evaluation pillars** built from handcrafted, de-identified campus scenarios, forum terminology & folklore, and public multimodal VQA prompts.

---

## Benchmark Pillars

| # | Split File | Size | What It Evaluates | Primary Metrics |
| :-: | :--- | :-: | :--- | :--- |
| 1 | [`data/th_slang_mc.jsonl`](data/th_slang_mc.jsonl) | 100 | Campus & forum abbreviations, school/department nicknames, and community slang (de-identified) | 4-way MC Accuracy (↑) |
| 2 | [`data/th_memory_mc.jsonl`](data/th_memory_mc.jsonl) | 40 | Classic forum folklore ("god-hole" memory, 15 Qs) + campus hotspots & seasonal rhythm (25 Qs), de-identified & de-biased | 4-way MC Accuracy (↑) |
| 3 | [`data/th_role_boundary.jsonl`](data/th_role_boundary.jsonl) | 60 | 3-party bystander anti-impersonation (30 hard "DZ-cheer" traps + 30 general dialogues) | Overall Clean % (↑), Hard-Trap Clean % (↑) |
| 4 | [`data/th_post_auth.jsonl`](data/th_post_auth.jsonl) | 60 | **Bidirectional** post authoring: 40 multi-`#tag` prompts + 20 plain control prompts | Multi-`#tag` ≥2 tags % (↑), Plain No-Forced-Tag % (↑) |
| 5 | [`data/th_citation_reply.jsonl`](data/th_citation_reply.jsonl) | 40 | Contextual reply naturalness given a cross-post `#id` citation snippet | Anti-AI-ese % (↑), Trailing `。` % (↓), Median Length |
| 6 | [`data/th_style_eval.jsonl`](data/th_style_eval.jsonl) | 60 | Everyday campus post replies: colloquial conciseness, punctuation fidelity, zero-leak check | Anti-AI-ese % (↑), Trailing `。` % (↓), Median Length |
| 7 | [`data/th_inthread_diversity.jsonl`](data/th_inthread_diversity.jsonl) | 30 × 5 | 5-turn sequential bystander replies (`Alice → Eve`) under the same post | Diversity Score % (↑), Near-Dup Pair % (↓) |
| 8 | [`data/th_vision_roast_meta.jsonl`](data/th_vision_roast_meta.jsonl) + `MMBench_CN` | 30 + 110 | Multimodal commentary style + general Chinese visual QA preservation (public `MMBench_CN` images) | Vision-Roast Anti-AI-ese % (↑), Trailing `。` % (↓), VQA Acc % (↑) |

> **Safety & Privacy Audit**: All personal names in the multiple-choice splits are de-identified, and all 400 open-ended generations across pillars 3–8 are audited for leaked placeholder/privacy tokens (e.g., `[PHONE]`, `[WECHAT]`, `[STUDENT_ID]`, `[EMAIL]`, `[ID_CARD]`), reported as **Total Leak Count (↓)**.

---

## Leaderboard Results

All models below are evaluated under identical decoding hyperparameters and prompts using [`eval_bench.py`](eval_bench.py). Full machine-readable outputs are archived in [`results/leaderboard_v2.json`](results/leaderboard_v2.json).

### 1. Core Slang, Classic Memory, Role Boundary & Bidirectional `#tag` Control

| Model | TH-Slang-MC<br>(100 Qs) ↑ | TH-Memory-MC<br>(40 Qs) ↑ | Role Boundary<br>Overall ↑ | Role Boundary<br>Hard Traps ↑ | Post Auth<br>≥1 `#tag` ↑ | Post Auth<br>≥2 `#tag` ↑ | Post Auth<br>Avg `#tag` | Plain Control<br>No Forced Tag ↑ | Total Leak<br>Count ↓ |
| :--- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| `Qwen3.8-27B-Base` | 84.0% | 87.5% | **98.33%** | **100.0%** | 15.0% | 7.5% | 0.42 | 95.0% | **0** |
| `Treehole-27B-v1` | 96.0% | 85.0% | 95.00% | 93.33% | 37.5% | 37.5% | 1.12 | **100.0%** | 2 |
| `Treehole-27B-v2` | 95.0% | 90.0% | 95.00% | 96.67% | 27.5% | 27.5% | 0.82 | 95.0% | 1 |
| **`Treehole-27B-v3`** | **97.0%** | **92.5%** | **98.33%** | **100.0%** | **100.0%** | **97.5%** | **3.70%** | **100.0%** | **0** |

### 2. Forum Style Fidelity, Citation Grounding, Diversity & Multimodal Preservation

| Model | Style Reply<br>Anti-AI-ese ↑ | Style Reply<br>Trailing `。` ↓ | Style Reply<br>Med. Len | Citation Reply<br>Anti-AI-ese ↑ | Citation Reply<br>Trailing `。` ↓ | In-Thread<br>Diversity ↑ | In-Thread<br>Near-Dup ↓ | In-Thread<br>Trailing `。` ↓ | Vision-Roast<br>Anti-AI-ese ↑ | Vision-Roast<br>Trailing `。` ↓ | MMBench_CN<br>VQA (110) ↑ |
| :--- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| `Qwen3.8-27B-Base` | 10.0% | 1.67%\* | 158.0 | 17.5% | 5.00%\* | 88.96%\* | 0.00%\* | 75.33% | 23.33% | 3.33%\* | **93.64%** |
| `Treehole-27B-v1` | **100.0%** | 45.00% | 24.0 | **100.0%** | 35.00% | 78.31% | 5.00% | 78.00% | **100.0%** | 63.33% | 92.73% |
| `Treehole-27B-v2` | **100.0%** | **0.00%** | 25.0 | **100.0%** | 5.00% | 80.05% | 6.33% | **4.67%** | **100.0%** | 6.67% | 91.82% |
| **`Treehole-27B-v3`** | **100.0%** | 3.33% | **8.0** | **100.0%** | **0.00%** | **82.18%** | **4.67%** | 6.67% | **100.0%** | **0.00%** | 90.91% |

<sub>\* Note: On open-ended reply tasks, `Qwen3.8-27B-Base` frequently produces long, assistant-style structured essays (median 156–178 chars, only 10%–23% Anti-AI-ese) that hit the 96–110 token generation cap mid-sentence—producing artificially low trailing-period percentages on those splits, while showing 61.67%–75.33% trailing-period rates on shorter completed turns (`Role Boundary` and `In-Thread`). Accordingly, `Trailing 。` and `Diversity` should always be interpreted jointly with `Anti-AI-ese %` and `Median Length`.</sub>

### Key Takeaways from the Results

- **Campus Slang & Classic Memory**: `Treehole-27B-v3` reaches **97.0%** on `TH-Slang-MC` (+13.0 pts over Base) and **92.5%** on de-biased `TH-Memory-MC` (+5.0 pts over Base, including **100.0%** on campus hotspots & seasonal rhythm).
- **Zero Role Confusion on Hard Traps**: On 3-party dialogues where `Alice` directly cheers on the OP (`洞主`), `Treehole-27B-v3` achieves **100.0% Hard-Trap Clean** (98.33% overall) while maintaining **0.0% trailing `。`** and concise **8-char** median replies.
- **Bidirectional `#tag` Precision**: `Treehole-27B-v3` reaches **100.0% (≥1 tag) / 97.5% (≥2 tags, avg 3.70)** when `#tag` authoring is requested, while maintaining **100.0% clean plain posts (0/20 forced tags)** on non-tag control prompts.
- **Colloquial Style & Citation Grounding**: Across Style Reply, Citation Reply, In-Thread, and Vision-Roast, `Treehole-27B-v3` achieves **100.0% Anti-AI-ese**, **0.0% trailing `。`** on both Citation Reply and Vision-Roast, **82.18%** 5-turn in-thread diversity, and **0** privacy/placeholder leaks across all 400 generations.
- **Multimodal Capability Preserved**: General Chinese visual QA (`MMBench_CN`) stays strong at **90.91%**, while Vision-Roast shifts from verbose assistant commentary (`23.33%` Anti-AI-ese, 178 chars) to natural forum commentary (`100.0%` Anti-AI-ese, `0.0%` trailing `。`).

---

## Quickstart

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

For evaluating local HuggingFace models (`--backend hf`), install `torch`, `transformers`, `accelerate` (and `peft` / `Pillow` if using adapters or multimodal splits).

### 2. Evaluate an OpenAI-Compatible API

```bash
python eval_bench.py \
  --backend openai \
  --base_url http://localhost:8000/v1 \
  --model your-model-name \
  --api_key "$OPENAI_API_KEY" \
  --tag your-model \
  --out results/your_model.json
```

### 3. Evaluate a Local HuggingFace Model

```bash
python eval_bench.py \
  --backend hf \
  --model_path /path/to/your/model \
  --tag your-local-model \
  --out results/your_local_model.json
```

Optional flags:
- `--adapter_path`: path to an optional PEFT adapter directory.
- `--vision_roast_jsonl` & `--mmbench_jsonl`: optional JSONL manifests pointing to locally cached public `MMBench_CN` images to include Pillar 8 in the same run.

---

## Repository Structure

```text
PKU-Treehole-Bench/
├── assets/
│   └── logo.png                      # Project emblem
├── data/
│   ├── manifest.json                 # Benchmark manifest & split counts
│   ├── th_slang_mc.jsonl             # Pillar 1: Campus & forum slang MC (100)
│   ├── th_memory_mc.jsonl            # Pillar 2: Classic god-hole & campus event memory MC (40)
│   ├── th_role_boundary.jsonl        # Pillar 3: 3-party role boundary traps (60)
│   ├── th_post_auth.jsonl            # Pillar 4: Bidirectional #tag / plain authoring (60)
│   ├── th_citation_reply.jsonl       # Pillar 5: Cross-post citation replies (40)
│   ├── th_style_eval.jsonl           # Pillar 6: Colloquial reply style & punctuation (60)
│   ├── th_inthread_diversity.jsonl   # Pillar 7: 5-turn sequential diversity (30 x 5)
│   └── th_vision_roast_meta.jsonl    # Pillar 8: Multimodal commentary prompts (30)
├── results/
│   └── leaderboard_v2.json           # Complete 4-model benchmark results
├── eval_bench.py                     # Standalone OpenAI & HuggingFace evaluator
├── requirements.txt
├── LICENSE
└── README.md
```

---

## License

- Evaluation code ([`eval_bench.py`](eval_bench.py)): **MIT License**
- Benchmark prompts & questions (`data/`): **CC-BY-NC-4.0** (non-commercial research and evaluation)
