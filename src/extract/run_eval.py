"""Run an extractor over the synthetic pack and score against expected.json.
Usage: python src/extract/run_eval.py --provider regex_baseline|gemini|groq [--model M] [--limit N]"""
import argparse, json, pathlib, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src" / "extract"))
from providers import get_chain, load_input; from prompt import SYSTEM, PROMPT_VERSION

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--provider", default="regex_baseline", help="e.g. gemini,groq (automatic failover) or regex_baseline"); ap.add_argument("--model")
    ap.add_argument("--limit", type=int); ap.add_argument("--inputs", default="text", choices=["text","png","pdf"], help="text = clean .txt; png/pdf = messy renders in data/rendered (run scripts/render_messy.py first)"); a = ap.parse_args()
    prov = get_chain(a.provider); n = 0; hit = dict(doc_type=0, date=0, total=0, counterparty=0); tot = dict(hit); errors = []
    for cdir in sorted((ROOT / "data" / "synthetic_clients").iterdir()):
        exp = json.loads((cdir / "expected.json").read_text())
        for d in exp["present"]:
            if "total" not in d: continue          # field-level eval only for invoices/receipts for now
            if a.limit and n >= a.limit: break
            n += 1
            f = cdir / d["file"] if a.inputs == "text" else ROOT / "data" / "rendered" / cdir.name / (pathlib.Path(d["file"]).stem + "." + a.inputs)
            try:
                text, img, mime = load_input(f)
                got = json.loads(prov.extract(SYSTEM, text or "Extract the fields from the attached document.", img, mime))
            except Exception as e: errors.append(f"{cdir.name}/{d['file']}: {e}"); continue
            checks = dict(doc_type=got.get("doc_type") == d["doc_type"], date=got.get("date") == d["date"],
                          total=got.get("total") is not None and abs(got["total"] - d["total"]) < 0.005,
                          counterparty=got.get("counterparty") == d["supplier_or_customer"])
            for k, v in checks.items(): tot[k] += 1; hit[k] += int(v)
            if not all(checks.values()): errors.append(f"{cdir.name}/{d['file']}: wrong {[k for k,v in checks.items() if not v]}")
            if "regex_baseline" not in a.provider: time.sleep(4)   # free-tier rate limits
    rep = dict(provider=prov.name, model=getattr(prov, "model", None), prompt_version=PROMPT_VERSION, inputs=a.inputs, docs=n,
               accuracy={k: round(hit[k] / tot[k], 3) if tot[k] else None for k in hit}, failovers=getattr(prov, 'events', []), errors=errors)
    safe = prov.name.replace("(", "_").replace(")", "").replace(",", "-"); out = ROOT / "evals" / f"report_{safe}_{a.inputs}_{PROMPT_VERSION}.json"; out.write_text(json.dumps(rep, indent=2)); print(json.dumps(rep, indent=2))
main()
