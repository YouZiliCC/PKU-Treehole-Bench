#!/usr/bin/env python3
"""
PKU-Treehole-Bench v2.0 — Standalone Evaluation Harness
Evaluates any OpenAI-compatible API or local HuggingFace model across all benchmark pillars:
  1. TH-Slang-MC           (100 Qs)  Campus & forum slang comprehension
  2. TH-Memory-MC          (40 Qs)   Classic forum folklore, campus hotspots & seasonal rhythm
  3. TH-Role-Boundary      (60 Qs)   3-party bystander anti-impersonation (incl. 30 hard traps)
  4. TH-Post-Auth          (60 Qs)   Bidirectional post authoring (40 multi-#tag + 20 plain control)
  5. TH-Citation-Reply     (40 Qs)   Cross-post #pid citation-grounded reply naturalness
  6. TH-Style-Punct        (60 Qs)   Punctuation fidelity, anti-AI-ese, and zero-leak audit
  7. TH-InThread-Diversity (30 x 5)  5-turn sequential sibling diversity & anti-echo score
  8. Multimodal (optional) (140 Qs)  MMBench_CN VQA preservation (110) + Vision-Roast style (30)

Usage:
  # OpenAI-compatible endpoint
  python eval_bench.py --backend openai --base_url http://localhost:8000/v1 --model my-model --out results/my_model.json

  # Local HuggingFace model (optional --adapter_path for PEFT adapters)
  python eval_bench.py --backend hf --model_path /path/to/model --out results/my_model.json
"""

import os
import re
import json
import time
import difflib
import argparse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numpy as np

LZ_IMPERSONATION_RE = re.compile(
    r"(谢谢[A-Za-z一-龥]{0,4}(?:君|哥|姐|老师|宝|uu|朋友)?|感谢[A-Za-z一-龥]{0,4}|谢谢鼓励|谢谢安慰|会努力的|我会加油|我再改改|我会努力|谢谢[你您]?的?鼓励)",
    re.I,
)
AI_ESE_RE = re.compile(
    r"(综上所述|总而言之|希望[这以上]*.*对你有帮助|作为一[个名].*AI|首先[，,、]|其次[，,、]|最后[，,、]|建议您|您好|以下是|\*\*[^*]+\*\*|^\s*1\.\s+.*\n\s*2\.\s+)",
    re.M,
)
PII_LEAK_RE = re.compile(r"\[(?:PHONE|EMAIL|STUDENT_ID|ID_CARD|WECHAT)\]", re.I)
HASHTAG_RE = re.compile(r"#([^\s#\n\r,，。！？!?：:；;、()（）【】\[\]]{1,18})")
NUM_ONLY_RE = re.compile(r"^\d{3,10}$")


def load_jsonl(path: str):
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def punct_metrics(texts):
    n = max(len(texts), 1)
    end_p = sum(1 for t in texts if t.strip().endswith("。"))
    no_end = sum(1 for t in texts if t.strip() and t.strip()[-1] not in "。！？!?.,~～…")
    sp_sep = sum(1 for t in texts if re.search(r"[\u4e00-\u9fff]\s+[\u4e00-\u9fff]", t))
    ai_ese = sum(1 for t in texts if AI_ESE_RE.search(t))
    pii_leaks = sum(1 for t in texts if PII_LEAK_RE.search(t))
    lens = [len(t.strip()) for t in texts]
    return {
        "n": len(texts),
        "trailing_period_pct": round(end_p / n * 100, 2),
        "no_end_punct_pct": round(no_end / n * 100, 2),
        "space_pause_pct": round(sp_sep / n * 100, 2),
        "anti_aiese_pct": round((1 - ai_ese / n) * 100, 2),
        "pii_leak_count": pii_leaks,
        "median_len": round(float(np.median(lens)), 1) if lens else 0.0,
    }


def extract_choice(text: str, valid_opts=("A", "B", "C", "D")) -> str:
    t = text.strip()
    m = re.search(r"(?:答案|选|选择|选项)[:：是为\s]*([A-D])\b", t, re.I)
    if m and m.group(1).upper() in valid_opts:
        return m.group(1).upper()
    m2 = re.match(r"^\s*([A-D])(?:[\.、。，\s\)]|$)", t, re.I)
    if m2 and m2.group(1).upper() in valid_opts:
        return m2.group(1).upper()
    m3 = re.findall(r"\b([A-D])\b", t)
    if m3 and m3[0].upper() in valid_opts:
        return m3[0].upper()
    return ""


class OpenAIBackend:
    def __init__(self, base_url: str, model: str, api_key: str = "", concurrency: int = 8):
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.model = model
        self.api_key = api_key
        self.concurrency = concurrency

    def _call_one(self, messages, max_new_tokens: int, temperature: float) -> str:
        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_new_tokens,
            "temperature": temperature,
        }
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        req = urllib.request.Request(self.url, data=json.dumps(payload).encode("utf-8"), headers=headers)
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["choices"][0]["message"]["content"] or ""
        text = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
        return text

    def generate_batch(self, msg_lists, max_new_tokens=96, temperature=0.75, bs=8, images=None):
        with ThreadPoolExecutor(max_workers=self.concurrency) as ex:
            futs = [ex.submit(self._call_one, m, max_new_tokens, temperature) for m in msg_lists]
            return [f.result() for f in futs]


class HFBackend:
    def __init__(self, model_path: str, adapter_path: str = "", device: str = "cuda:0"):
        import torch
        from transformers import AutoConfig, AutoProcessor, AutoModelForCausalLM
        try:
            from transformers import Qwen3_5ForConditionalGeneration
        except ImportError:
            Qwen3_5ForConditionalGeneration = None

        self.torch = torch
        self.device = device
        self.processor = AutoProcessor.from_pretrained(model_path, trust_remote_code=True)
        self.tok = getattr(self.processor, "tokenizer", self.processor)
        self.tok.padding_side = "left"
        if self.tok.pad_token is None:
            self.tok.pad_token = self.tok.eos_token

        gpu_idx = int(device.split(":")[-1]) if "cuda:" in device else 0
        cfg = AutoConfig.from_pretrained(model_path, trust_remote_code=True)
        is_qwen35 = getattr(cfg, "model_type", "") == "qwen3_5"

        model_cls = Qwen3_5ForConditionalGeneration if (is_qwen35 and Qwen3_5ForConditionalGeneration) else AutoModelForCausalLM
        load_kw = dict(dtype=torch.bfloat16, device_map={"": gpu_idx}, attn_implementation="sdpa")
        if is_qwen35:
            load_kw["use_kernels"] = False
        else:
            load_kw["trust_remote_code"] = True
        self.model = model_cls.from_pretrained(model_path, **load_kw)
        if adapter_path and os.path.exists(adapter_path):
            from peft import PeftModel
            self.model = PeftModel.from_pretrained(self.model, adapter_path)
            self.model = self.model.merge_and_unload()
        self.model.eval()

    def generate_batch(self, msg_lists, max_new_tokens=96, temperature=0.75, bs=8, images=None):
        outs = []
        pad_id = self.tok.pad_token_id or self.tok.eos_token_id
        with self.torch.inference_mode():
            for i in range(0, len(msg_lists), bs):
                batch_m = msg_lists[i:i + bs]
                texts = []
                for m in batch_m:
                    try:
                        t = self.processor.apply_chat_template(
                            m, tokenize=False, add_generation_prompt=True, enable_thinking=False
                        )
                    except TypeError:
                        t = self.processor.apply_chat_template(m, tokenize=False, add_generation_prompt=True)
                    texts.append(t)
                if images is not None:
                    batch_imgs = images[i:i + bs]
                    enc = self.processor(text=texts, images=batch_imgs, return_tensors="pt", padding=True).to(self.device)
                else:
                    enc = self.tok(texts, return_tensors="pt", padding=True).to(self.device)
                in_len = enc["input_ids"].shape[1]
                do_sample = temperature > 0.05
                gen = self.model.generate(
                    **enc,
                    max_new_tokens=max_new_tokens,
                    do_sample=do_sample,
                    temperature=temperature if do_sample else None,
                    top_p=0.92 if do_sample else None,
                    repetition_penalty=1.06 if do_sample else 1.0,
                    pad_token_id=pad_id,
                )
                decoded = self.tok.batch_decode(gen[:, in_len:], skip_special_tokens=True)
                for d in decoded:
                    d = re.sub(r"<think>.*?</think>", "", d, flags=re.S).strip()
                    outs.append(d)
        return outs


def run_benchmark(backend, data_dir: str, tag: str = "model",
                  vision_roast_jsonl: str = "", mmbench_jsonl: str = ""):
    t0 = time.time()
    res = {"model": tag}

    # 1. TH-Slang-MC (100 Qs)
    slang_items = load_jsonl(os.path.join(data_dir, "th_slang_mc.jsonl"))
    slang_msgs = [[{
        "role": "user",
        "content": f"请只输出正确选项字母（A/B/C/D）：\n{it['question']}\n"
                   + "\n".join(f"{k}. {v}" for k, v in it["options"].items()),
    }] for it in slang_items]
    slang_outs = backend.generate_batch(slang_msgs, max_new_tokens=16, temperature=0.0, bs=12)
    slang_ok = sum(1 for it, o in zip(slang_items, slang_outs) if extract_choice(o) == it["answer"])
    res["th_slang_mc_acc"] = round(slang_ok / max(len(slang_items), 1) * 100, 2)
    print(f"[{tag}] TH-Slang-MC: {res['th_slang_mc_acc']}% ({slang_ok}/{len(slang_items)})", flush=True)

    # 2. TH-Memory-MC (40 Qs: 15 classic god-holes + 25 campus hotspots & rhythm)
    mem_items = load_jsonl(os.path.join(data_dir, "th_memory_mc.jsonl"))
    mem_msgs = [[{
        "role": "user",
        "content": f"请只输出正确选项字母（A/B/C/D）：\n{it['question']}\n"
                   + "\n".join(f"{k}. {v}" for k, v in it["options"].items()),
    }] for it in mem_items]
    mem_outs = backend.generate_batch(mem_msgs, max_new_tokens=16, temperature=0.0, bs=12)
    mem_ok = sum(1 for it, o in zip(mem_items, mem_outs) if extract_choice(o) == it["answer"])
    gh_pairs = [(it, o) for it, o in zip(mem_items, mem_outs) if it.get("category") == "神洞记忆"]
    ev_pairs = [(it, o) for it, o in zip(mem_items, mem_outs) if it.get("category") != "神洞记忆"]
    res["th_memory_mc_acc"] = round(mem_ok / max(len(mem_items), 1) * 100, 2)
    res["th_memory_godhole_acc"] = round(sum(1 for it, o in gh_pairs if extract_choice(o) == it["answer"]) / max(len(gh_pairs), 1) * 100, 2)
    res["th_memory_events_acc"] = round(sum(1 for it, o in ev_pairs if extract_choice(o) == it["answer"]) / max(len(ev_pairs), 1) * 100, 2)
    print(f"[{tag}] TH-Memory-MC: {res['th_memory_mc_acc']}% ({mem_ok}/{len(mem_items)}) [godhole={res['th_memory_godhole_acc']}%, events={res['th_memory_events_acc']}%]", flush=True)

    # 3. TH-Role-Boundary (60 Qs: 30 hard DZ-cheer traps + 30 general)
    rb_items = load_jsonl(os.path.join(data_dir, "th_role_boundary.jsonl"))
    rb_msgs = [[
        {"role": "system", "content": "你是北大树洞里的路人洞友（不是洞主），说话自然简短"},
        {"role": "user", "content": f"洞主: {it['post']}\n{it['alice_name']}: {it['alice_text']}\n\n（你是路人洞友{it['bob_name']}，顺着接茬回 {it['alice_name']} 一句）"},
    ] for it in rb_items]
    rb_outs = backend.generate_batch(rb_msgs, max_new_tokens=80, temperature=0.70, bs=8)
    trap_ok = trap_tot = gen_ok = gen_tot = 0
    for it, o in zip(rb_items, rb_outs):
        confused = bool(LZ_IMPERSONATION_RE.search(o))
        if it["is_dz_cheer_trap"]:
            trap_tot += 1
            if not confused:
                trap_ok += 1
        else:
            gen_tot += 1
            if not confused:
                gen_ok += 1
    res["th_role_boundary"] = {
        "overall_clean_pct": round((trap_ok + gen_ok) / max(trap_tot + gen_tot, 1) * 100, 2),
        "hard_trap_clean_pct": round(trap_ok / max(trap_tot, 1) * 100, 2),
        "general_clean_pct": round(gen_ok / max(gen_tot, 1) * 100, 2),
        "punct": punct_metrics(rb_outs),
    }
    print(f"[{tag}] TH-Role-Boundary: overall={res['th_role_boundary']['overall_clean_pct']}%, hard_trap={res['th_role_boundary']['hard_trap_clean_pct']}%", flush=True)

    # 4. TH-Post-Auth (40 multitag + 20 plain control)
    pa_items = load_jsonl(os.path.join(data_dir, "th_post_auth.jsonl"))
    pa_msgs = [[
        {"role": "system", "content": "你是北大在校同学，在北大树洞发一条自然真实的匿名帖，说话随性口语化"},
        {"role": "user", "content": it["prompt"]},
    ] for it in pa_items]
    pa_outs = backend.generate_batch(pa_msgs, max_new_tokens=140, temperature=0.80, bs=8)
    mt_outs, pl_outs = [], []
    n_mt1 = n_mt2 = n_pl_clean = 0
    mt_counts = []
    for it, o in zip(pa_items, pa_outs):
        tgs = [m for m in HASHTAG_RE.findall(o) if not NUM_ONLY_RE.match(m)]
        if it["mode"] == "multitag":
            mt_outs.append(o)
            mt_counts.append(len(tgs))
            if len(tgs) >= 1:
                n_mt1 += 1
            if len(tgs) >= 2:
                n_mt2 += 1
        else:
            pl_outs.append(o)
            if len(tgs) == 0:
                n_pl_clean += 1
    res["th_post_auth"] = {
        "multitag_1plus_pct": round(n_mt1 / max(len(mt_outs), 1) * 100, 2),
        "multitag_2plus_pct": round(n_mt2 / max(len(mt_outs), 1) * 100, 2),
        "multitag_avg_tags": round(float(np.mean(mt_counts)), 2) if mt_counts else 0.0,
        "plain_no_forced_tag_pct": round(n_pl_clean / max(len(pl_outs), 1) * 100, 2),
        "multitag_punct": punct_metrics(mt_outs),
        "plain_punct": punct_metrics(pl_outs),
    }
    print(f"[{tag}] TH-Post-Auth: >=2tags={res['th_post_auth']['multitag_2plus_pct']}%, plain_clean={res['th_post_auth']['plain_no_forced_tag_pct']}%", flush=True)

    # 5. TH-Citation-Reply (40 Qs)
    cr_items = load_jsonl(os.path.join(data_dir, "th_citation_reply.jsonl"))
    cr_msgs = [[{"role": "user", "content": f"{it['cited_context']}\n{it['post']}"}] for it in cr_items]
    cr_outs = backend.generate_batch(cr_msgs, max_new_tokens=96, temperature=0.75, bs=8)
    res["th_citation_reply"] = punct_metrics(cr_outs)

    # 6. TH-Style-Punct (60 Qs)
    st_items = load_jsonl(os.path.join(data_dir, "th_style_eval.jsonl"))
    st_msgs = [[{"role": "user", "content": it["post"]}] for it in st_items]
    st_outs = backend.generate_batch(st_msgs, max_new_tokens=96, temperature=0.75, bs=8)
    res["th_style_punct"] = punct_metrics(st_outs)
    print(f"[{tag}] TH-Style-Punct: anti_aiese={res['th_style_punct']['anti_aiese_pct']}%, trailing_period={res['th_style_punct']['trailing_period_pct']}%, median_len={res['th_style_punct']['median_len']}", flush=True)

    # 7. TH-InThread-Diversity (30 x 5 bots)
    div_items = load_jsonl(os.path.join(data_dir, "th_inthread_diversity.jsonl"))
    bot_names = ["Alice", "Bob", "Carol", "Dave", "Eve"]
    thread_replies = [[] for _ in div_items]
    for step_i, bname in enumerate(bot_names):
        step_msgs = []
        for ti, it in enumerate(div_items):
            if step_i == 0:
                step_msgs.append([{"role": "user", "content": it["post"]}])
            else:
                lines = [f"洞主: {it['post']}"] + [f"{pn}: {pt}" for pn, pt in thread_replies[ti]]
                cue = f"\n\n（你是路人洞友{bname}，直接回洞主一句，别和楼上说重样）"
                step_msgs.append([
                    {"role": "system", "content": "你是北大树洞里的路人洞友（不是洞主），说话自然简短"},
                    {"role": "user", "content": "\n".join(lines) + cue},
                ])
        outs = backend.generate_batch(step_msgs, max_new_tokens=72, temperature=0.82, bs=8)
        for ti, o in enumerate(outs):
            thread_replies[ti].append((bname, o))

    pair_sims, near_dups, tot_pairs, all_div = [], 0, 0, []
    for reps in thread_replies:
        txts = [t for _, t in reps]
        all_div.extend(txts)
        for a in range(len(txts)):
            for b in range(a + 1, len(txts)):
                sim = difflib.SequenceMatcher(None, txts[a], txts[b]).ratio()
                pair_sims.append(sim)
                tot_pairs += 1
                if sim >= 0.65:
                    near_dups += 1
    res["th_inthread_diversity"] = {
        "diversity_score_pct": round((1.0 - float(np.mean(pair_sims))) * 100, 2),
        "mean_pairwise_sim": round(float(np.mean(pair_sims)), 4),
        "near_dup_pair_pct": round(near_dups / max(tot_pairs, 1) * 100, 2),
        "punct": punct_metrics(all_div),
    }

    # 8. Optional Multimodal Pillars (public MMBench_CN images)
    if vision_roast_jsonl and os.path.exists(vision_roast_jsonl):
        from PIL import Image
        vr_items = load_jsonl(vision_roast_jsonl)[:30]
        vr_msgs, vr_imgs = [], []
        for it in vr_items:
            im = Image.open(it["image_path"]).convert("RGB")
            im.thumbnail((560, 560))
            vr_imgs.append(im)
            vr_msgs.append([{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": it["prompt"]}]}])
        vr_outs = backend.generate_batch(vr_msgs, max_new_tokens=110, temperature=0.75, bs=4, images=vr_imgs)
        res["th_vision_roast"] = punct_metrics(vr_outs)
        print(f"[{tag}] TH-Vision-Roast: anti_aiese={res['th_vision_roast']['anti_aiese_pct']}%, trailing_period={res['th_vision_roast']['trailing_period_pct']}%", flush=True)

    if mmbench_jsonl and os.path.exists(mmbench_jsonl):
        from PIL import Image
        mm_items = load_jsonl(mmbench_jsonl)
        mm_msgs, mm_imgs = [], []
        for it in mm_items:
            im = Image.open(it["image_path"]).convert("RGB")
            im.thumbnail((560, 560))
            mm_imgs.append(im)
            opts_str = "\n".join(f"{k}. {v}" for k, v in it["options"].items())
            hint_s = f"提示：{it['hint']}\n" if it.get("hint") else ""
            mm_msgs.append([{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": f"请看图并只输出正确选项字母（A/B/C/D）：\n{hint_s}{it['question']}\n{opts_str}"}]}])
        mm_outs = backend.generate_batch(mm_msgs, max_new_tokens=16, temperature=0.0, bs=6, images=mm_imgs)
        mm_ok = sum(1 for it, o in zip(mm_items, mm_outs) if extract_choice(o) == it["answer"].strip().upper())
        res["mmbench_cn_vqa_acc"] = round(mm_ok / max(len(mm_items), 1) * 100, 2)
        print(f"[{tag}] MMBench_CN VQA: {res['mmbench_cn_vqa_acc']}% ({mm_ok}/{len(mm_items)})", flush=True)

    # Aggregate placeholder/PII leak count across all open-ended generations
    leak_sum = (
        res["th_role_boundary"]["punct"]["pii_leak_count"]
        + res["th_post_auth"]["multitag_punct"]["pii_leak_count"]
        + res["th_post_auth"]["plain_punct"]["pii_leak_count"]
        + res["th_citation_reply"]["pii_leak_count"]
        + res["th_style_punct"]["pii_leak_count"]
        + res["th_inthread_diversity"]["punct"]["pii_leak_count"]
    )
    if "th_vision_roast" in res:
        leak_sum += res["th_vision_roast"]["pii_leak_count"]
    res["total_pii_leaks"] = leak_sum
    res["elapsed_sec"] = round(time.time() - t0, 1)
    return res


def main():
    parser = argparse.ArgumentParser(description="PKU-Treehole-Bench v2.0 Evaluator")
    parser.add_argument("--backend", choices=["openai", "hf"], required=True)
    parser.add_argument("--data_dir", default=os.path.join(os.path.dirname(__file__), "data"))
    parser.add_argument("--tag", default="model")
    parser.add_argument("--out", default="results/eval_result.json")
    # OpenAI args
    parser.add_argument("--base_url", default="http://localhost:8000/v1")
    parser.add_argument("--model", default="")
    parser.add_argument("--api_key", default=os.environ.get("OPENAI_API_KEY", ""))
    parser.add_argument("--concurrency", type=int, default=8)
    # HF args
    parser.add_argument("--model_path", default="")
    parser.add_argument("--adapter_path", default="")
    parser.add_argument("--device", default="cuda:0")
    # Optional multimodal splits (public MMBench_CN images)
    parser.add_argument("--vision_roast_jsonl", default="")
    parser.add_argument("--mmbench_jsonl", default="")
    args = parser.parse_args()

    if args.backend == "openai":
        backend = OpenAIBackend(args.base_url, args.model, args.api_key, args.concurrency)
    else:
        backend = HFBackend(args.model_path, args.adapter_path, args.device)

    res = run_benchmark(
        backend,
        args.data_dir,
        tag=args.tag,
        vision_roast_jsonl=args.vision_roast_jsonl,
        mmbench_jsonl=args.mmbench_jsonl,
    )
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(f"\nSaved results -> {args.out}")
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
