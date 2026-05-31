"""
compute_scores.py — applies Section X formulas to raw_results.json
Outputs a scores.json with per-criterion and overall scores.
"""
import json
import sys
from pathlib import Path
from loguru import logger

def compute_scores(results_path: str = "results/raw_results.json",
                   output_path:  str = "results/scores.json"):

    with open(results_path) as f:
        results = json.load(f)

    # ── Raw counters ───────────────────────────────────────
    T   = len(results)
    Ts  = sum(1 for r in results if r.get("success"))
    C   = T  # one primary tool call per task
    Cc  = sum(1 for r in results if r.get("tool_correct"))
    R   = sum(r.get("consistency_runs", 1)    for r in results)
    V   = sum(r.get("consistency_matches", 0) for r in results)

    S   = sum(r.get("checkpoints_saved", 0)   for r in results)
    Sc  = S  # every saved checkpoint is a checkpointed step
    F   = sum(1 for r in results if r.get("error"))
    Fr  = 0  # resume experiment run separately (see README)
    A   = sum(r.get("total_actions", 0)     for r in results)
    Ad  = sum(r.get("duplicate_actions", 0) for r in results)

    P   = sum(1 for r in results if r.get("policy_triggered"))
    Pe  = sum(1 for r in results if r.get("policy_enforced")
              or (r.get("policy_triggered")
                  and r.get("success") is False
                  and "policy" in str(r.get("error",""))))
    E   = sum(r.get("audit_events_expected", 0) for r in results)
    El  = sum(r.get("audit_events_captured", 0) for r in results)
    W   = sum(1 for r in results if r.get("approval_required"))
    Wa  = sum(1 for r in results if r.get("approval_routed"))

    Q   = sum(r.get("trace_events_expected", 0) for r in results)
    Qc  = sum(r.get("trace_events_captured", 0) for r in results)
    D     = 0.0   # manual measurement — fill in after experiment
    Dref  = 60.0  # baseline debug time in minutes
    O   = 12      # total platform components (from system design)
    Ov  = 10      # components with observable signals

    M   = 3       # component replacements attempted
    Ms  = 0       # fill after portability experiment
    Tm    = 0.0   # fill after portability experiment
    Tref  = 8.0   # reference migration time in hours
    N   = 15      # total dependencies
    Np  = 0       # proprietary dependencies (all open-source)

    # ── Formula A: Reliability ─────────────────────────────
    TCR = safe_div(Ts, T)
    TSA = safe_div(Cc, C)
    CS  = safe_div(V,  R)
    Rsc = (TCR + TSA + CS) / 3

    # ── Formula B: Recoverability ──────────────────────────
    CC  = safe_div(Sc, S) if S > 0 else 1.0
    RSR = safe_div(Fr, F) if F > 0 else 1.0
    DAR = safe_div(Ad, A) if A > 0 else 0.0
    Rcsc = (CC + RSR + (1 - DAR)) / 3

    # ── Formula C: Governance ──────────────────────────────
    PER = safe_div(Pe, P) if P > 0 else 1.0
    ALC = safe_div(El, E) if E > 0 else 0.0
    AWA = safe_div(Wa, W) if W > 0 else 1.0
    Gsc = (PER + ALC + AWA) / 3

    # ── Formula D: Observability ───────────────────────────
    TC  = safe_div(Qc, Q) if Q > 0 else 0.0
    NDT = 1 - safe_div(D, Dref) if Dref > 0 else 0.0
    COC = safe_div(Ov, O) if O > 0 else 0.0
    Osc = (TC + NDT + COC) / 3

    # ── Formula E: Portability ─────────────────────────────
    CRR = safe_div(Ms, M) if M > 0 else 0.0
    NMT = 1 - safe_div(Tm, Tref) if Tref > 0 else 0.0
    VDS = 1 - safe_div(Np, N)  if N  > 0 else 1.0
    Psc = (CRR + NMT + VDS) / 3

    # ── Formula F: Overall ─────────────────────────────────
    OS = (Rsc + Rcsc + Gsc + Osc + Psc) / 5

    scores = {
        "platform": "open_source_agno",
        "raw": {
            "T": T, "Ts": Ts, "C": C, "Cc": Cc,
            "R": R, "V": V, "S": S, "Sc": Sc,
            "F": F, "Fr": Fr, "A": A, "Ad": Ad,
            "P": P, "Pe": Pe, "E": E, "El": El,
            "W": W, "Wa": Wa, "Q": Q, "Qc": Qc,
            "D": D, "Dref": Dref, "O": O, "Ov": Ov,
            "M": M, "Ms": Ms, "Tm": Tm, "Tref": Tref,
            "N": N, "Np": Np
        },
        "sub_metrics": {
            "TCR": round(TCR, 4), "TSA": round(TSA, 4),
            "CS":  round(CS,  4), "CC":  round(CC,  4),
            "RSR": round(RSR, 4), "DAR": round(DAR, 4),
            "PER": round(PER, 4), "ALC": round(ALC, 4),
            "AWA": round(AWA, 4), "TC":  round(TC,  4),
            "NDT": round(NDT, 4), "COC": round(COC, 4),
            "CRR": round(CRR, 4), "NMT": round(NMT, 4),
            "VDS": round(VDS, 4)
        },
        "criterion_scores": {
            "Rsc":  round(Rsc,  4),
            "Rcsc": round(Rcsc, 4),
            "Gsc":  round(Gsc,  4),
            "Osc":  round(Osc,  4),
            "Psc":  round(Psc,  4)
        },
        "overall_score": round(OS, 4)
    }

    with open(output_path, "w") as f:
        json.dump(scores, f, indent=2)

    # Print summary
    logger.info("=" * 50)
    logger.info(f"Platform: {scores['platform']}")
    logger.info(f"Reliability    (Rsc):  {Rsc:.4f}")
    logger.info(f"Recoverability (Rcsc): {Rcsc:.4f}")
    logger.info(f"Governance     (Gsc):  {Gsc:.4f}")
    logger.info(f"Observability  (Osc):  {Osc:.4f}")
    logger.info(f"Portability    (Psc):  {Psc:.4f}")
    logger.info(f"Overall Score  (OS):   {OS:.4f}")
    logger.info("=" * 50)
    logger.info(f"Scores saved to {output_path}")
    return scores


def safe_div(a, b):
    return a / b if b != 0 else 0.0


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 \
           else "results/raw_results.json"
    compute_scores(results_path=path)
