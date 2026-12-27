import csv
import io
import json
import os
import re
import socket
import sys
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

import requests
import urllib3.util.connection as urllib3_conn

# Force IPv4 so Windows Python TLS connections to HF CDN remain stable
urllib3_conn.allowed_gai_family = lambda: socket.AF_INET

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from app.service.regexEngine import RegexEngine
from app.service.localNlpEngine import LocalNlpEngine
from app.service.messageService import MessageService

CACHE_DIR = os.path.join(os.path.dirname(__file__), ".cache")


def ensure_cached(url: str, filename: str, max_bytes: Optional[int] = None) -> str:
    os.makedirs(CACHE_DIR, exist_ok=True)
    path = os.path.join(CACHE_DIR, filename)
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return path
    print(f"[download] Fetching {filename} ...", flush=True)
    with requests.get(url, stream=True, timeout=60) as resp:
        resp.raise_for_status()
        with open(path, "wb") as f:
            written = 0
            for chunk in resp.iter_content(chunk_size=1024 * 64):
                if chunk:
                    f.write(chunk)
                    written += len(chunk)
                    if max_bytes and written >= max_bytes:
                        break
    print(f"[download] Cached {filename} ({os.path.getsize(path):,} bytes)", flush=True)
    return path


def compute_percentiles(values: List[float]) -> Dict[str, float]:
    if not values:
        return {"p50_ms": 0.0, "p95_ms": 0.0, "p99_ms": 0.0, "mean_ms": 0.0}
    s = sorted(values)
    n = len(s)
    return {
        "p50_ms": round(s[min(n - 1, int(n * 0.50))], 4),
        "p95_ms": round(s[min(n - 1, int(n * 0.95))], 4),
        "p99_ms": round(s[min(n - 1, int(n * 0.99))], 4),
        "mean_ms": round(sum(s) / n, 4),
    }


def norm_merchant(value: Optional[str]) -> str:
    if not value:
        return ""
    return re.sub(r'[^a-z0-9]', '', value.lower())


def merchant_matches(pred: Optional[str], expected: Optional[str]) -> bool:
    pn, en = norm_merchant(pred), norm_merchant(expected)
    if not pn or not en or pn == "unknown":
        return False
    return pn == en or en in pn or pn in en


def text_has_merchant_hint(raw_text: str, expected_merchant: str) -> bool:
    """Checks whether expected ground-truth merchant/beneficiary is actually present in raw SMS text."""
    raw_norm = norm_merchant(raw_text)
    tokens = [re.sub(r'[^a-z0-9]', '', t.lower()) for t in expected_merchant.split() if len(t) >= 3]
    exp_norm = norm_merchant(expected_merchant)
    if exp_norm and exp_norm in raw_norm:
        return True
    return any(tok in raw_norm for tok in tokens)


def evaluate_tarizvi_split(name: str, filepath: str, pipelines: Dict[str, Callable]) -> Dict[str, Any]:
    with open(filepath, "r", encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]

    report: Dict[str, Any] = {"dataset": name, "samples": len(rows), "pipelines": {}}
    failures: List[Dict[str, Any]] = []

    for pname, fn in pipelines.items():
        latencies: List[float] = []
        parsed_ok = 0
        amt_exact = 0
        type_ok = 0
        bal_trap_total = 0
        bal_trap_ok = 0
        acct_total = 0
        acct_ok = 0
        merch_total = 0
        merch_ok = 0
        mode_total = 0
        mode_ok = 0

        for idx, row in enumerate(rows):
            text = row["text"]
            lbl = row["label"]
            t0 = time.perf_counter()
            res = fn(text)
            latencies.append((time.perf_counter() - t0) * 1000.0)

            has_bal = lbl.get("balance") is not None and abs(float(lbl["balance"]) - float(lbl["amount"])) > 0.01
            if has_bal:
                bal_trap_total += 1

            exp_acct = lbl.get("account_last4")
            if exp_acct:
                acct_total += 1

            exp_merch = lbl.get("counterparty")
            if exp_merch:
                merch_total += 1

            exp_chan = (lbl.get("channel") or "").upper()
            mapped_mode = {
                "UPI": "UPI",
                "CARD": "CARD",
                "ATM": "CARD",
                "IMPS": "NET_BANKING",
                "NEFT": "NET_BANKING",
                "RTGS": "NET_BANKING",
                "NACH": "NET_BANKING",
            }.get(exp_chan)
            if mapped_mode:
                mode_total += 1

            if res is None:
                if pname.startswith("3.") and len(failures) < 12:
                    failures.append({"split": name, "reason": "REJECTED_NONE", "text": text[:160], "expected": lbl})
                continue

            parsed_ok += 1
            pred_amt = float(res["amount"])
            exp_amt = float(lbl["amount"])
            is_amt_ok = abs(pred_amt - exp_amt) < 0.01
            if is_amt_ok:
                amt_exact += 1
                if has_bal:
                    bal_trap_ok += 1
            elif pname.startswith("3.") and len(failures) < 12:
                failures.append({"split": name, "reason": f"AMT_MISMATCH({pred_amt} vs {exp_amt})", "text": text[:160]})

            if (res["transaction_type"] or "").lower() == (lbl["direction"] or "").lower():
                type_ok += 1
            elif pname.startswith("3.") and len(failures) < 12:
                failures.append({"split": name, "reason": f"TYPE_MISMATCH({res['transaction_type']} vs {lbl['direction']})", "text": text[:160]})

            if exp_acct and res.get("account_ref") and str(exp_acct) in str(res["account_ref"]):
                acct_ok += 1

            if exp_merch and merchant_matches(res.get("merchant"), exp_merch):
                merch_ok += 1

            if mapped_mode and res.get("payment_mode") == mapped_mode:
                mode_ok += 1

        n = max(len(rows), 1)
        report["pipelines"][pname] = {
            "parse_rate_pct": round(parsed_ok / n * 100, 2),
            "amount_exact_pct": round(amt_exact / n * 100, 2),
            "direction_acc_pct": round(type_ok / n * 100, 2),
            "balance_trap_immunity_pct": round(bal_trap_ok / max(bal_trap_total, 1) * 100, 2),
            "account_match_pct": round(acct_ok / max(acct_total, 1) * 100, 2),
            "merchant_match_pct": round(merch_ok / max(merch_total, 1) * 100, 2),
            "payment_mode_pct": round(mode_ok / max(mode_total, 1) * 100, 2),
            "denominators": {
                "total": len(rows),
                "balance_traps": bal_trap_total,
                "account": acct_total,
                "merchant": merch_total,
                "payment_mode": mode_total,
            },
            **compute_percentiles(latencies),
        }

    report["sample_failures_hybrid"] = failures
    return report


def evaluate_finee_english(filepath: str, pipelines: Dict[str, Callable]) -> Dict[str, Any]:
    rows: List[Tuple[str, Dict[str, Any], bool]] = []
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            obj = json.loads(line)
            asst = json.loads(obj["messages"][2]["content"])
            if asst.get("language") in ("hi", "ta", "te", "bn", "kn"):
                continue
            sms = obj["messages"][1]["content"].split("\n\n", 1)[-1].strip()
            is_icici_real_style = ("Call 18002662" in sms or "SMS BLOCK" in sms) and "account" in asst
            rows.append((sms, asst, is_icici_real_style))

    def _score_subset(subset_name: str, subset: List[Tuple[str, Dict[str, Any], bool]]) -> Dict[str, Any]:
        sub_report: Dict[str, Any] = {"subset": subset_name, "samples": len(subset), "pipelines": {}}
        for pname, fn in pipelines.items():
            latencies: List[float] = []
            parsed_ok = 0
            amt_strict = 0
            amt_text_grounded = 0
            amt_text_grounded_denom = 0
            type_denom = 0
            type_ok = 0
            acct_denom = 0
            acct_ok = 0
            merch_grounded_denom = 0
            merch_grounded_ok = 0

            for sms, lbl, _ in subset:
                t0 = time.perf_counter()
                res = fn(sms)
                latencies.append((time.perf_counter() - t0) * 1000.0)

                gt_amt = lbl.get("amount")
                sms_flat = sms.replace(",", "")
                # Check if FinEE text kept the decimal (or exact integer) vs synthetic decimal mismatch
                has_exact_text_amt = gt_amt is not None and (
                    str(gt_amt) in sms_flat or (float(gt_amt).is_integer() and str(int(gt_amt)) in sms_flat)
                    or f"{float(gt_amt):.2f}" in sms_flat or f"{float(gt_amt):.1f}" in sms_flat
                )
                if has_exact_text_amt:
                    amt_text_grounded_denom += 1

                gt_type = lbl.get("type")
                if gt_type in ("debit", "credit"):
                    type_denom += 1

                gt_acct = lbl.get("account")
                if gt_acct:
                    acct_denom += 1

                gt_merch = lbl.get("merchant") or lbl.get("beneficiary")
                is_merch_grounded = bool(gt_merch and text_has_merchant_hint(sms, str(gt_merch)))
                if is_merch_grounded:
                    merch_grounded_denom += 1

                if res is None:
                    continue
                parsed_ok += 1

                if gt_amt is not None:
                    pred_amt = float(res["amount"])
                    if abs(pred_amt - float(gt_amt)) < 0.01:
                        amt_strict += 1
                        if has_exact_text_amt:
                            amt_text_grounded += 1

                if gt_type in ("debit", "credit") and (res["transaction_type"] or "").lower() == gt_type:
                    type_ok += 1

                if gt_acct and res.get("account_ref") and str(gt_acct) in str(res["account_ref"]):
                    acct_ok += 1

                if is_merch_grounded and merchant_matches(res.get("merchant"), str(gt_merch)):
                    merch_grounded_ok += 1

            n = max(len(subset), 1)
            sub_report["pipelines"][pname] = {
                "parse_rate_pct": round(parsed_ok / n * 100, 2),
                "amount_strict_pct": round(amt_strict / n * 100, 2),
                "amount_text_faithful_pct": round(amt_text_grounded / max(amt_text_grounded_denom, 1) * 100, 2),
                "direction_acc_pct": round(type_ok / max(type_denom, 1) * 100, 2),
                "account_match_pct": round(acct_ok / max(acct_denom, 1) * 100, 2),
                "merchant_grounded_pct": round(merch_grounded_ok / max(merch_grounded_denom, 1) * 100, 2),
                "denominators": {
                    "total": len(subset),
                    "text_faithful_amt": amt_text_grounded_denom,
                    "account": acct_denom,
                    "grounded_merchant": merch_grounded_denom,
                },
                **compute_percentiles(latencies),
            }
        return sub_report

    real_icici = [r for r in rows if r[2]]
    return {
        "full_english": _score_subset("FinEE test.jsonl (English)", rows),
        "icici_real_style": _score_subset("FinEE test.jsonl (Real-Format ICICI)", real_icici),
    }


def evaluate_real_wild_and_negative_gates(
    gandharv_path: str, spam_path: str, hybrid_fn: Callable
) -> Dict[str, Any]:
    # 1. Gandharvbakshi 10K Real Indian Mobile SMS
    otps: List[str] = []
    real_bank_txns: List[str] = []
    with open(gandharv_path, "r", encoding="utf-8", errors="replace") as f:
        reader = csv.DictReader(f)
        for row in reader:
            txt = str(row.get("sms_text") or "").strip()
            if not txt:
                continue
            is_otp = str(row.get("predicted_is_otp", "")).strip().lower() == "true"
            if is_otp:
                otps.append(txt)
            elif re.search(r'\b(?:debited|credited|spent|upi)\b', txt, re.IGNORECASE):
                real_bank_txns.append(txt)

    otp_rejected = 0
    otp_fp_samples: List[str] = []
    for txt in otps:
        if hybrid_fn(txt) is None:
            otp_rejected += 1
        elif len(otp_fp_samples) < 5:
            otp_fp_samples.append(txt[:140])

    bank_parsed = 0
    bank_debit = 0
    bank_credit = 0
    bank_rejected_samples: List[str] = []
    for txt in real_bank_txns:
        res = hybrid_fn(txt)
        if res is not None:
            bank_parsed += 1
            if res["transaction_type"] == "DEBIT":
                bank_debit += 1
            else:
                bank_credit += 1
        elif len(bank_rejected_samples) < 5:
            bank_rejected_samples.append(txt[:140])

    # 2. UCI SMS Spam Collection (5,574 real messages)
    spam_total = 0
    spam_rejected = 0
    spam_fp_samples: List[str] = []
    with open(spam_path, "r", encoding="latin-1", errors="replace") as f:
        reader = csv.reader(f)
        next(reader, None)  # header
        for row in reader:
            if len(row) < 2:
                continue
            txt = row[1].strip()
            if not txt:
                continue
            spam_total += 1
            if hybrid_fn(txt) is None:
                spam_rejected += 1
            elif len(spam_fp_samples) < 5:
                spam_fp_samples.append(txt[:140])

    return {
        "real_indian_otp_gate": {
            "total_otps": len(otps),
            "correctly_rejected": otp_rejected,
            "rejection_rate_pct": round(otp_rejected / max(len(otps), 1) * 100, 2),
            "false_positive_rate_pct": round((len(otps) - otp_rejected) / max(len(otps), 1) * 100, 2),
            "sample_false_positives": otp_fp_samples,
        },
        "real_indian_bank_sms_wild": {
            "total_candidates": len(real_bank_txns),
            "parsed_count": bank_parsed,
            "parse_coverage_pct": round(bank_parsed / max(len(real_bank_txns), 1) * 100, 2),
            "debit_count": bank_debit,
            "credit_count": bank_credit,
            "sample_rejected": bank_rejected_samples,
        },
        "uci_spam_negative_control": {
            "total_messages": spam_total,
            "correctly_rejected": spam_rejected,
            "rejection_rate_pct": round(spam_rejected / max(spam_total, 1) * 100, 2),
            "false_positive_rate_pct": round((spam_total - spam_rejected) / max(spam_total, 1) * 100, 2),
            "sample_false_positives": spam_fp_samples,
        },
    }


def main():
    test_id_path = ensure_cached(
        "https://huggingface.co/datasets/TARizvi/indian-bank-txn-parsing/raw/main/test_id.jsonl",
        "tarizvi_test_id.jsonl",
    )
    test_ood_path = ensure_cached(
        "https://huggingface.co/datasets/TARizvi/indian-bank-txn-parsing/raw/main/test_ood.jsonl",
        "tarizvi_test_ood.jsonl",
    )
    finee_test_path = ensure_cached(
        "https://huggingface.co/datasets/Ranjit0034/finee-dataset/resolve/main/data/test.jsonl",
        "finee_test.jsonl",
    )
    gandharv_path = ensure_cached(
        "https://huggingface.co/datasets/gandharvbakshi/SMS-dataset-sample-10k/resolve/main/sample_10k.csv",
        "gandharv_sample_10k.csv",
    )
    uci_spam_path = ensure_cached(
        "https://raw.githubusercontent.com/mohitgupta-omg/Kaggle-SMS-Spam-Collection-Dataset-/master/spam.csv",
        "uci_spam.csv",
    )

    regex_engine = RegexEngine()
    nlp_engine = LocalNlpEngine()
    hybrid_service = MessageService()

    print(f"\n[engine] spaCy model active: {nlp_engine.nlp is not None}", flush=True)

    # Compare all 3 tiers cleanly (note Tier 2 includes spaCy NER overhead)
    all_pipelines = {
        "1. Regex Only": regex_engine.parse,
        "2. Local NLP (spaCy)": nlp_engine.parse,
        "3. Hybrid (Regex -> spaCy)": hybrid_service.process_message,
    }
    fast_and_hybrid = {
        "1. Regex Only": regex_engine.parse,
        "3. Hybrid (Regex -> spaCy)": hybrid_service.process_message,
    }

    print("[eval] Running TARizvi test_id...", flush=True)
    tarizvi_id = evaluate_tarizvi_split("TARizvi test_id", test_id_path, all_pipelines)
    print("[eval] Running TARizvi test_ood...", flush=True)
    tarizvi_ood = evaluate_tarizvi_split("TARizvi test_ood", test_ood_path, all_pipelines)
    print("[eval] Running FinEE test.jsonl (English)...", flush=True)
    finee_res = evaluate_finee_english(finee_test_path, fast_and_hybrid)
    print("[eval] Running Real 10K Mobile SMS & UCI Spam gates...", flush=True)
    wild_res = evaluate_real_wild_and_negative_gates(gandharv_path, uci_spam_path, hybrid_service.process_message)

    summary = {
        "spacy_enabled": nlp_engine.nlp is not None,
        "tarizvi_in_distribution": tarizvi_id,
        "tarizvi_out_of_distribution": tarizvi_ood,
        "finee": finee_res,
        "wild_and_rejection": wild_res,
    }

    out_path = os.path.join(os.path.dirname(__file__), "public_benchmark_results.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("\n" + "=" * 88)
    print("BENCHMARK 1: TARizvi/indian-bank-txn-parsing (500 ID + 500 OOD Held-Out)")
    print("=" * 88)
    for split_rep in (tarizvi_id, tarizvi_ood):
        print(f"\n-- {split_rep['dataset']} ({split_rep['samples']} samples) --")
        print(f"{'Pipeline':<28} | {'Parse%':>6} | {'Amt%':>6} | {'BalTrap%':>8} | {'Type%':>6} | {'Acct%':>6} | {'Merch%':>6} | {'p50(ms)':>7} | {'p95(ms)':>7}")
        print("-" * 102)
        for pname, m in split_rep["pipelines"].items():
            print(
                f"{pname:<28} | {m['parse_rate_pct']:>6.1f} | {m['amount_exact_pct']:>6.1f} | "
                f"{m['balance_trap_immunity_pct']:>8.1f} | {m['direction_acc_pct']:>6.1f} | "
                f"{m['account_match_pct']:>6.1f} | {m['merchant_match_pct']:>6.1f} | "
                f"{m['p50_ms']:>7.3f} | {m['p95_ms']:>7.3f}"
            )

    print("\n" + "=" * 88)
    print("BENCHMARK 2: Ranjit0034/finee-dataset (Held-Out test.jsonl English + Real-Format ICICI)")
    print("=" * 88)
    for key in ("full_english", "icici_real_style"):
        sub = finee_res[key]
        print(f"\n-- {sub['subset']} ({sub['samples']} samples) --")
        print(f"{'Pipeline':<28} | {'Parse%':>6} | {'AmtStrict%':>10} | {'AmtFaith%':>9} | {'Type%':>6} | {'Acct%':>6} | {'MerchGrd%':>9} | {'p50(ms)':>7} | {'p95(ms)':>7}")
        print("-" * 108)
        for pname, m in sub["pipelines"].items():
            print(
                f"{pname:<28} | {m['parse_rate_pct']:>6.1f} | {m['amount_strict_pct']:>10.1f} | "
                f"{m['amount_text_faithful_pct']:>9.1f} | {m['direction_acc_pct']:>6.1f} | "
                f"{m['account_match_pct']:>6.1f} | {m['merchant_grounded_pct']:>9.1f} | "
                f"{m['p50_ms']:>7.3f} | {m['p95_ms']:>7.3f}"
            )

    print("\n" + "=" * 88)
    print("BENCHMARK 3 & 4: Real Indian Mobile SMS (10K) & UCI SMS Spam Collection (5.5K)")
    print("=" * 88)
    otp = wild_res["real_indian_otp_gate"]
    bank = wild_res["real_indian_bank_sms_wild"]
    spam = wild_res["uci_spam_negative_control"]
    print(f"Real Indian OTP Rejection Gate ({otp['total_otps']} OTPs): {otp['rejection_rate_pct']}% rejected (FPR: {otp['false_positive_rate_pct']}%)")
    print(f"UCI SMS Spam Control ({spam['total_messages']} msgs): {spam['rejection_rate_pct']}% rejected (FPR: {spam['false_positive_rate_pct']}%)")
    print(f"Real Indian Bank SMS Wild ({bank['total_candidates']} msgs): {bank['parse_coverage_pct']}% parsed ({bank['debit_count']} DEBIT / {bank['credit_count']} CREDIT)")
    print(f"\nSaved detailed results to {out_path}")


if __name__ == "__main__":
    main()
