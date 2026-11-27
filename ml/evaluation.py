"""Evaluation of skill extraction and matching against HUMAN labels only.

If labels do not exist yet, results say "not yet evaluated". Nothing here generates,
imputes or simulates labels. docs/EVALUATION.md is rewritten from these results.
"""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import UTC, datetime
from typing import Any

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.config import REPO_ROOT, get_settings
from core.logging import get_logger
from core.models import JobSkill, Skill
from ml.labels import read_gold, read_profiles, read_ratings
from ml.matching import METHODS, MatchEngine, Profile
from ml.metrics import mrr, ndcg_at_k, precision_at_k, prf

log = get_logger(__name__)
NOT_EVALUATED = "not yet evaluated"
RESULTS_FILE = "evaluation.json"


# ---------------- skill extraction ----------------
def evaluate_skills(session: Session) -> dict[str, Any]:
    gold = read_gold()
    if not gold:
        return {"status": NOT_EVALUATED, "reason": "No gold labels in data/gold/gold_skills.jsonl"}
    names = {s.id: s.name for s in session.scalars(select(Skill))}
    pred: dict[tuple[str, int], set[str]] = defaultdict(set)
    ids = [g["job_id"] for g in gold]
    for job_id, skill_id, method in session.execute(
        select(JobSkill.job_id, JobSkill.skill_id, JobSkill.method).where(JobSkill.job_id.in_(ids))
    ):
        pred[(method, job_id)].add(names[skill_id])
    out: dict[str, Any] = {
        "status": "ok",
        "n_documents": len(gold),
        "labelers": sorted({g["labeler"] for g in gold}),
        "out_of_taxonomy_labels": sum(len(g.get("unknown", [])) for g in gold),
        "methods": {},
    }
    for method in ("dictionary", "linked"):
        tp = fp = fn = 0
        per_doc = []
        for g in gold:
            truth = set(g["skills"]) | {f"unknown:{u.lower()}" for u in g.get("unknown", [])}
            p = pred.get((method, g["job_id"]), set())
            t, f_p, f_n = len(p & truth), len(p - truth), len(truth - p)
            tp, fp, fn = tp + t, fp + f_p, fn + f_n
            per_doc.append(prf(t, f_p, f_n))
        mp, mr, mf = prf(tp, fp, fn)
        out["methods"][method] = {
            "micro_precision": round(mp, 4),
            "micro_recall": round(mr, 4),
            "micro_f1": round(mf, 4),
            "macro_f1": round(float(np.mean([d[2] for d in per_doc])), 4),
            "tp": tp,
            "fp": fp,
            "fn": fn,
        }
    return out


# ---------------- matching ----------------
def _graded_labels() -> dict[str, dict[int, float]]:
    agg: dict[tuple[str, int], list[int]] = defaultdict(list)
    for r in read_ratings():
        agg[(r["profile_id"], r["job_id"])].append(r["rating"])
    out: dict[str, dict[int, float]] = defaultdict(dict)
    for (pid, jid), vals in agg.items():
        out[pid][jid] = float(np.mean(vals))
    return out


def inter_rater_agreement() -> dict[str, Any]:
    from sklearn.metrics import cohen_kappa_score

    by_pair: dict[tuple[str, int], dict[str, int]] = defaultdict(dict)
    for r in read_ratings():
        by_pair[(r["profile_id"], r["job_id"])][r["rater"]] = r["rating"]
    a, b = [], []
    for raters in by_pair.values():
        if len(raters) >= 2:
            vals = list(raters.values())
            a.append(vals[0])
            b.append(vals[1])
    if len(a) < 20:
        return {"status": NOT_EVALUATED, "pairs_with_2_raters": len(a), "min_needed": 20}
    return {
        "status": "ok",
        "pairs": len(a),
        "weighted_kappa": round(float(cohen_kappa_score(a, b, weights="quadratic")), 4),
        "exact_agreement": round(float(np.mean(np.array(a) == np.array(b))), 4),
    }


def evaluate_matching(engine: MatchEngine, train_ranker: bool = True) -> dict[str, Any]:
    labels = _graded_labels()
    profiles = read_profiles()
    if not labels or not engine.ready:
        return {
            "status": NOT_EVALUATED,
            "reason": "No human ratings in data/ratings/ratings.jsonl"
            if not labels
            else "No index built",
        }
    assert engine.corpus is not None
    pos = {j["id"]: i for i, j in enumerate(engine.corpus.jobs)}
    queries = []
    for pid, rel in labels.items():
        if pid not in profiles:
            continue
        cand = [(pos[j], r) for j, r in rel.items() if j in pos]
        if len(cand) >= 2:
            queries.append((pid, Profile(skills=profiles[pid]["skills"]), cand))
    if not queries:
        return {"status": NOT_EVALUATED, "reason": "Ratings exist but none map to indexed jobs"}

    results: dict[str, Any] = {
        "status": "ok",
        "n_queries": len(queries),
        "n_judgements": sum(len(c) for _, _, c in queries),
        "protocol": "Re-rank each profile's rated jobs (condensed lists); "
        "relevant = mean rating >= 1.",
        "methods": {},
    }
    feats, ys, groups = [], [], []
    for method in [m for m in METHODS if m != "ranker"]:
        if method not in engine.available_methods():
            results["methods"][method] = {"status": "unavailable"}
            continue
        nd, rr, p5, p10 = [], [], [], []
        for _gi, (_, prof, cand) in enumerate(queries):
            score, sig = engine.scores(prof, method)
            ranked = sorted(cand, key=lambda c: -score[c[0]])
            rels = [r for _, r in ranked]
            nd.append(ndcg_at_k(rels, 10))
            rr.append(mrr(rels))
            p5.append(precision_at_k(rels, 5))
            p10.append(precision_at_k(rels, 10))
        results["methods"][method] = {
            "ndcg@10": round(float(np.mean(nd)), 4),
            "mrr": round(float(np.mean(rr)), 4),
            "p@5": round(float(np.mean(p5)), 4),
            "p@10": round(float(np.mean(p10)), 4),
        }
    for gi, (_, prof, cand) in enumerate(queries):
        sig = engine.signals(prof)
        fm = engine.feature_matrix(sig)
        for idx, r in cand:
            feats.append(fm[idx])
            ys.append(round(r))
            groups.append(gi)
    results["methods"]["ranker"] = _ranker_cv(
        engine, np.array(feats), np.array(ys), np.array(groups), queries, train_ranker
    )
    results["inter_rater"] = inter_rater_agreement()
    return results


def _ranker_cv(
    engine: MatchEngine, X: np.ndarray, y: np.ndarray, g: np.ndarray, queries: list, train: bool
) -> dict[str, Any]:
    n_groups = len(set(g.tolist()))
    if n_groups < 3:
        return {"status": NOT_EVALUATED, "reason": f"needs >= 3 rated profiles, have {n_groups}"}
    from lightgbm import LGBMRanker
    from sklearn.model_selection import GroupKFold

    nd, rr, p5, p10 = [], [], [], []
    for tr, te in GroupKFold(n_splits=min(5, n_groups)).split(X, y, g):
        order = np.argsort(g[tr], kind="stable")
        tr = tr[order]
        _, counts = np.unique(g[tr], return_counts=True)
        model = LGBMRanker(
            objective="lambdarank",
            n_estimators=200,
            learning_rate=0.05,
            num_leaves=15,
            min_child_samples=5,
            verbose=-1,
        )
        model.fit(X[tr], y[tr], group=counts)
        for grp in np.unique(g[te]):
            idx = te[g[te] == grp]
            s = np.asarray(model.predict(X[idx]))
            rels = [float(r) for r in y[idx][np.argsort(-s)]]
            nd.append(ndcg_at_k(rels, 10))
            rr.append(mrr(rels))
            p5.append(precision_at_k(rels, 5))
            p10.append(precision_at_k(rels, 10))
    out = {
        "ndcg@10": round(float(np.mean(nd)), 4),
        "mrr": round(float(np.mean(rr)), 4),
        "p@5": round(float(np.mean(p5)), 4),
        "p@10": round(float(np.mean(p10)), 4),
        "cv": f"GroupKFold by profile, {min(5, n_groups)} folds",
    }
    if train:
        import joblib

        order = np.argsort(g, kind="stable")
        _, counts = np.unique(g[order], return_counts=True)
        final = LGBMRanker(
            objective="lambdarank",
            n_estimators=200,
            learning_rate=0.05,
            num_leaves=15,
            min_child_samples=5,
            verbose=-1,
        )
        final.fit(X[order], y[order], group=counts)
        joblib.dump(final, engine.dir / "ranker.joblib")
        out["trained"] = True
    return out


# ---------------- tracking + report ----------------
def log_mlflow(skills: dict[str, Any], matching: dict[str, Any]) -> None:
    try:
        import mlflow
    except ImportError:
        return
    uri = get_settings().mlflow_tracking_uri or f"file:{REPO_ROOT / 'mlruns'}"
    mlflow.set_tracking_uri(uri)
    mlflow.set_experiment("skillmatch")
    if skills.get("status") == "ok":
        for m, v in skills["methods"].items():
            with mlflow.start_run(run_name=f"skills-{m}"):
                mlflow.log_params(
                    {"task": "skill_extraction", "method": m, "n_documents": skills["n_documents"]}
                )
                mlflow.log_metrics(
                    {k: v[k] for k in ("micro_precision", "micro_recall", "micro_f1", "macro_f1")}
                )
    if matching.get("status") == "ok":
        for m, v in matching["methods"].items():
            if "ndcg@10" in v:
                with mlflow.start_run(run_name=f"match-{m}"):
                    mlflow.log_params(
                        {"task": "matching", "method": m, "n_queries": matching["n_queries"]}
                    )
                    mlflow.log_metrics(
                        {k.replace("@", "_at_"): v[k] for k in ("ndcg@10", "mrr", "p@5", "p@10")}
                    )


def save_results(skills: dict[str, Any], matching: dict[str, Any]) -> dict[str, Any]:
    res = {"generated_at": datetime.now(UTC).isoformat(), "skills": skills, "matching": matching}
    d = get_settings().artifacts_dir
    d.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(res, indent=2)
    (d / RESULTS_FILE).write_text(payload)
    docs = REPO_ROOT / "docs"
    if docs.is_dir():
        # Committed copy: lets the deployed site show results made on your machine.
        (docs / RESULTS_FILE).write_text(payload + "\n")
        (docs / "EVALUATION.md").write_text(render_markdown(res))
    return res


def load_results() -> dict[str, Any]:
    for p in (get_settings().artifacts_dir / RESULTS_FILE, REPO_ROOT / "docs" / RESULTS_FILE):
        if p.exists():
            return json.loads(p.read_text())
    return {
        "generated_at": None,
        "skills": {"status": NOT_EVALUATED},
        "matching": {"status": NOT_EVALUATED},
    }


def render_markdown(res: dict[str, Any]) -> str:
    s, m = res["skills"], res["matching"]
    L = [
        "# Evaluation",
        "",
        "> This file is generated by `skillmatch eval-skills` and `skillmatch eval-match`.",
        "> Every number comes from human labels. Nothing is simulated or estimated.",
        "",
        f"Last generated: {res['generated_at'] or 'never'}",
        "",
        "## 1. Skill extraction",
        "",
    ]
    if s.get("status") != "ok":
        L += [
            f"**Status: {NOT_EVALUATED}.** {s.get('reason', '')}",
            "",
            "To evaluate: run `skillmatch label-gold --labeler <you>` and hand-label about 300 "
            "postings, then `skillmatch eval-skills`.",
            "",
        ]
    else:
        L += [
            f"Gold set: {s['n_documents']} postings labelled by {', '.join(s['labelers'])}. "
            f"Out-of-taxonomy labels: {s['out_of_taxonomy_labels']} (they count as misses).",
            "",
            "| Method | Micro P | Micro R | Micro F1 | Macro F1 | TP | FP | FN |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for name, v in s["methods"].items():
            L.append(
                f"| {name} | {v['micro_precision']:.3f} | {v['micro_recall']:.3f} | "
                f"{v['micro_f1']:.3f} | {v['macro_f1']:.3f} | {v['tp']} | {v['fp']} | {v['fn']} |"
            )
        L.append("")
    L += ["## 2. Matching (ablation)", ""]
    if m.get("status") != "ok":
        L += [
            f"**Status: {NOT_EVALUATED}.** {m.get('reason', '')}",
            "",
            "To evaluate: create consenting rater profiles with `skillmatch rate add-profile`, "
            "rate pooled jobs with `skillmatch rate session`, then run `skillmatch eval-match`.",
            "",
        ]
    else:
        L += [
            f"{m['n_queries']} profiles, {m['n_judgements']} human judgements. {m['protocol']}",
            "",
            "| Method | NDCG@10 | MRR | P@5 | P@10 | Notes |",
            "|---|---|---|---|---|---|",
        ]
        for name, v in m["methods"].items():
            if "ndcg@10" in v:
                L.append(
                    f"| {name} | {v['ndcg@10']:.3f} | {v['mrr']:.3f} | {v['p@5']:.3f} | "
                    f"{v['p@10']:.3f} | {v.get('cv', '')} |"
                )
            else:
                L.append(
                    f"| {name} | - | - | - | - | {v.get('status', '')} {v.get('reason', '')} |"
                )
        ir = m.get("inter_rater", {})
        L += [
            "",
            "Inter-rater agreement: "
            + (
                f"quadratic-weighted kappa {ir['weighted_kappa']:.3f} over {ir['pairs']} pairs."
                if ir.get("status") == "ok"
                else f"{NOT_EVALUATED} (needs 20+ jobs rated by two people)."
            ),
        ]
    L += [
        "",
        "## Method notes",
        "",
        "- Skill extraction is scored as set overlap per posting (micro = pooled counts, "
        "macro = mean of per-posting F1).",
        "- Matching uses condensed-list evaluation: each method re-ranks the jobs that were "
        "actually rated for a profile, so unrated jobs are never assumed irrelevant.",
        "- Candidates shown to raters were pooled from every method's top 10 and shuffled "
        "with the method hidden.",
        "- The LightGBM ranker is evaluated with GroupKFold by profile, so no profile's "
        "ratings are in both training and test folds.",
        "",
    ]
    return "\n".join(L)
