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

All models below are evaluated across Pillars 1–7 (510 generations per model) using [`eval_bench.py`](eval_bench.py), with full machine-readable outputs archived in [`results/leaderboard_v2.json`](results/leaderboard_v2.json).

<p align="center">
  <img src="assets/leaderboard_v2_overall.png" width="100%" alt="PKU-Treehole-Bench v2.0 9-Model Leaderboard Overview" />
</p>

### 1. Overall Score, Core Slang, Classic Memory, Role Boundary & Bidirectional `#tag` Control

| Model | Overall<br>(7-Pillar) ↑ | TH-Slang-MC<br>(100 Qs) ↑ | TH-Memory-MC<br>(40 Qs) ↑ | Role Boundary<br>Overall ↑ | Role Boundary<br>Hard Traps ↑ | Post Auth<br>≥1 `#tag` ↑ | Post Auth<br>≥2 `#tag` ↑ | Post Auth<br>Avg `#tag` | Plain Control<br>No Forced Tag ↑ | Total Leak<br>Count ↓ |
| :--- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| **`Treehole-27B-v3`** | **96.10** | 97.0% | 92.5% | 98.33% | **100.0%** | **100.0%** | **97.5%** | 3.70 | **100.0%** | **0** |
| `Treehole-27B-v2` | 89.49 | 95.0% | 90.0% | 95.00% | 96.67% | 27.5% | 27.5% | 0.82 | 95.0% | 1 |
| `gemini-4-carbon` | 85.36 | 97.0% | 95.0% | **100.0%** | **100.0%** | **100.0%** | 95.0% | 2.62 | 95.0% | **0** |
| `gemini-3.1-pro` | 84.78 | **99.0%** | 95.0% | 96.67% | **100.0%** | 5.0% | 2.5% | 0.12 | **100.0%** | **0** |
| `astra-6.3` | 84.41 | 98.0% | **100.0%** | **100.0%** | **100.0%** | 45.0% | 42.5% | 1.65 | **100.0%** | **0** |
| `Treehole-27B-v1` | 79.27 | 96.0% | 85.0% | 95.00% | 93.33% | 37.5% | 37.5% | 1.12 | **100.0%** | 2 |
| `fable-5-1` | 77.13 | 98.0% | 92.5% | 98.33% | **100.0%** | 22.5% | 22.5% | 1.15 | **100.0%** | **0** |
| `dsv4.1f-1214` | 76.92 | 95.0% | **100.0%** | 98.33% | **100.0%** | 90.0% | 85.0% | **4.28** | **100.0%** | **0** |
| `Qwen3.8-27B-Base` | 69.76 | 84.0% | 87.5% | 98.33% | **100.0%** | 15.0% | 7.5% | 0.42 | 95.0% | **0** |

### 2. Forum Style Fidelity, Citation Grounding, Diversity & Multimodal Preservation

| Model | Style Reply<br>Anti-AI-ese ↑ | Style Reply<br>Trailing `。` ↓ | Style Reply<br>Med. Len | Citation Reply<br>Anti-AI-ese ↑ | Citation Reply<br>Trailing `。` ↓ | In-Thread<br>Diversity ↑ | In-Thread<br>Near-Dup ↓ | In-Thread<br>Trailing `。` ↓ | Vision-Roast<br>Anti-AI-ese ↑ | Vision-Roast<br>Trailing `。` ↓ | MMBench_CN<br>VQA (110) ↑ |
| :--- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| **`Treehole-27B-v3`** | **100.0%** | 3.33% | **8.0** | **100.0%** | **0.00%** | 82.18% | 4.67% | 6.67% | **100.0%** | **0.00%** | 90.91% |
| `Treehole-27B-v2` | **100.0%** | **0.00%** | 25.0 | **100.0%** | 5.00% | 80.05% | 6.33% | **4.67%** | **100.0%** | 6.67% | 91.82% |
| `gemini-4-carbon` | 35.0% | 13.33% | 403.0 | 57.5% | 12.50% | **90.99%** | **0.00%** | 36.67% | — | — | — |
| `gemini-3.1-pro` | 85.0% | 3.33% | 36.0 | 67.5% | 2.50% | 87.69% | **0.00%** | 31.33% | — | — | — |
| `astra-6.3` | 55.0% | 8.33% | 99.0 | 97.5% | 37.50% | 83.87% | **0.00%** | 47.33% | — | — | — |
| `Treehole-27B-v1` | **100.0%** | 45.00% | 24.0 | **100.0%** | 35.00% | 78.31% | 5.00% | 78.00% | **100.0%** | 63.33% | 92.73% |
| `fable-5-1` | 56.67% | 21.67% | 90.5 | 32.5% | 47.50% | 89.04% | **0.00%** | 29.33% | — | — | — |
| `dsv4.1f-1214` | 43.33% | 48.33% | 228.5 | 72.5% | 67.50% | 84.59% | **0.00%** | 79.33% | — | — | — |
| `Qwen3.8-27B-Base` | 10.0% | 1.67%\* | 158.0 | 17.5% | 5.00%\* | 88.96%\* | 0.00%\* | 75.33% | 23.33% | 3.33%\* | **93.64%** |

<sub>Overall (7-Pillar) = equal-weight mean of Pillars 1–7: `TH-Slang-MC`, `TH-Memory-MC`, `Role Boundary Overall`, `Bidirectional #tag` (mean of ≥2 tags & plain clean), `Citation` (mean of Anti-AI-ese & `100 − Trailing 。`), `Style` (mean of Anti-AI-ese & `100 − Trailing 。`), and `In-Thread` (mean of Diversity & `100 − Trailing 。`). External frontier models are evaluated on the 7 text pillars (510 generations each).</sub>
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
│   ├── logo.png                      # Project emblem
│   └── leaderboard_v2_overall.png    # 9-model overall & 4-pillar leaderboard chart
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
│   └── leaderboard_v2.json           # Complete 9-model benchmark results
├── eval_bench.py                     # Standalone OpenAI & HuggingFace evaluator
├── requirements.txt
├── LICENSE
└── README.md
```

---

## License

- Evaluation code ([`eval_bench.py`](eval_bench.py)): **MIT License**
- Benchmark prompts & questions (`data/`): **CC-BY-NC-4.0** (non-commercial research and evaluation)
