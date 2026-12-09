"""Collect and manually evaluate paired traditional-LLM and agentic answers.

Run from the project root with the backend running:
    python -m backend.evaluation.comparative_evaluation collect --cases 1
    python -m backend.evaluation.comparative_evaluation score
    python -m backend.evaluation.comparative_evaluation summary

The baseline uses the same configured model without external tools.
The agentic condition uses the actual persistent research workflow and
requires a human to approve its plan. No self-reported verification label
is treated as independent ground truth. No evaluation values are fabricated.
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from time import perf_counter
from typing import Any

import requests
from pydantic import BaseModel, Field

from backend.core.config import OPENAI_MODEL
from backend.services.llm_service import generate_structured_response
from backend.services.cost_service import calculate_cost


API = "http://127.0.0.1:8000/api/v1"
RESULT_PATH = Path("data/evaluation/comparative_results.json")
SUMMARY_PATH = Path("data/evaluation/comparative_summary.json")
QUESTIONS = [
    "How does retrieval-augmented generation improve factual accuracy in large language models?",
    "How do multi-agent systems support evidence-grounded fact-checking?",
    "What are the benefits and limitations of deep learning for image recognition?",
]


class BaselineCitation(BaseModel):
    title: str
    doi: str | None
    url: str | None


class BaselineClaim(BaseModel):
    claim: str
    references: list[BaselineCitation] = Field(default_factory=list)


class BaselineAnswer(BaseModel):
    claims: list[BaselineClaim] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


def read_results() -> dict:
    if RESULT_PATH.exists():
        return json.loads(RESULT_PATH.read_text(encoding="utf-8"))
    return {"model": OPENAI_MODEL, "cases": []}


def save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    temporary.replace(path)


def save(data: dict) -> None:
    save_json(RESULT_PATH, data)


def api(method: str, path: str, body: dict | None = None) -> dict:
    response = requests.request(
        method, API + path, json=body, timeout=(5, 300)
    )
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, dict):
        raise RuntimeError("Unexpected workflow response")
    return data


def baseline(question: str) -> dict:
    started = perf_counter()
    response = generate_structured_response(
        prompt=question,
        system_prompt=(
            "Answer the research question in concise, independently assessable "
            "factual claims, preferably three to five. Provide a publication "
            "reference for each claim if known, including DOI or URL when known. "
            "Do not invent metadata; omit unknown identifiers. State uncertainty "
            "and limitations. You have no external search tools or supplied papers."
        ),
        schema=BaselineAnswer
    )
    elapsed = perf_counter() - started
    parsed = response["parsed"]
    return {
        "status": "completed",
        "model": response["model"],
        "elapsed_seconds": elapsed,
        "input_tokens": response["input_tokens"],
        "output_tokens": response["output_tokens"],
        "total_tokens": response["total_tokens"],
        "estimated_cost": calculate_cost(
            response["model"], response["input_tokens"], response["output_tokens"]
        ),
        "claims": [item.model_dump() for item in parsed.claims],
        "limitations": parsed.limitations,
    }


def normalize_agentic(response: dict, elapsed: float) -> dict:
    state = response.get("state") or {}
    report = state.get("final_report") or {}
    if not isinstance(report, dict):
        report = {}
    evidence = {
        item.get("evidence_id"): item
        for item in (report.get("evidence_references") or [])
        if isinstance(item, dict)
    }
    claims = []
    for item in (report.get("claims") or []):
        refs = []
        seen = set()
        for evidence_id in item.get("evidence_ids", []):
            e = evidence.get(evidence_id)
            if not e:
                continue
            key = (e.get("source_doi") or e.get("source_url") or e.get("source_title"))
            if key in seen:
                continue
            seen.add(key)
            refs.append({
                "title": e.get("source_title"),
                "doi": e.get("source_doi"),
                "url": e.get("source_url"),
                "passage": e.get("passage"),
            })
        claims.append({
            "claim": item.get("claim", ""),
            "references": refs,
        })
    status = state.get("status") or response.get("status")
    return {
        "status": status,
        "model": OPENAI_MODEL,
        "thread_id": response.get("thread_id"),
        "elapsed_seconds": elapsed,
        "input_tokens": state.get("input_tokens"),
        "output_tokens": state.get("output_tokens"),
        "total_tokens": state.get("total_tokens"),
        "embedding_tokens": state.get("embedding_tokens"),
        "estimated_cost": state.get("estimated_cost"),
        "claims": claims,
        "limitations": report.get("limitations") or [],
        "errors": state.get("errors") or [],
        "has_report": bool(report),
    }


def collect(cases: int) -> None:
    results = read_results()
    if results.get("model") != OPENAI_MODEL:
        raise ValueError("Existing results use a different model. Archive the results file before collecting a new comparison.")
    print(f"Configured LLM: {OPENAI_MODEL}", flush=True)
    print("This collection makes paid LLM calls. Human approval time is excluded from agentic execution timing.", flush=True)
    if input("Start collection? Type yes: ").strip().lower() != "yes":
        return

    for question in QUESTIONS[:cases]:
        case = next((c for c in results["cases"] if c["question"] == question), None)
        if case is None:
            case = {"question": question, "runs": {}}
            results["cases"].append(case)
        runs = case["runs"]
        print("\nQUESTION:", question, flush=True)

        if runs.get("baseline", {}).get("status") != "completed":
            try:
                print("Running baseline LLM...", flush=True)
                runs["baseline"] = baseline(question)
                print("Baseline completed.", flush=True)
            except Exception as exc:
                runs["baseline"] = {"status": "failed", "error_type": type(exc).__name__}
                print("Baseline failed:", type(exc).__name__, flush=True)
            save(results)

        if runs.get("agentic", {}).get("has_report"):
            print("Agentic report already collected; skipping duplicate run.", flush=True)
            continue
        if runs.get("agentic", {}).get("thread_id"):
            print("An unfinished agentic session exists. Inspect thread ID in the results file before rerunning.", flush=True)
            continue

        try:
            print("Creating agentic research plan...", flush=True)
            start = perf_counter()
            planned = api("POST", "/workflow/start", {"question": question, "document_id": None})
            planning_elapsed = perf_counter() - start
            thread = planned.get("thread_id")
            runs["agentic"] = {
                "status": planned.get("status"),
                "thread_id": thread,
                "planning_seconds": planning_elapsed,
            }
            save(results)

            if not thread or not planned.get("awaiting_approval"):
                runs["agentic"] = normalize_agentic(planned, planning_elapsed)
                save(results)
                print("Plan not awaiting approval. Inspect the saved workflow state.", flush=True)
                continue

            print("\nReview the actual generated plan:", flush=True)
            print(json.dumps((planned.get("state") or {}).get("research_plan"), indent=2, ensure_ascii=False))
            if input("Approve this plan? Type yes: ").strip().lower() != "yes":
                runs["agentic"]["status"] = "not_approved"
                save(results)
                print("Plan not approved; no agentic comparison result generated.")
                continue

            print("Running approved research workflow...", flush=True)
            start = perf_counter()
            completed = api("POST", f"/workflow/{thread}/approve", {})
            elapsed = planning_elapsed + perf_counter() - start
            runs["agentic"] = normalize_agentic(completed, elapsed)
            runs["agentic"]["planning_seconds"] = planning_elapsed
            save(results)
            print("Agentic status:", runs["agentic"]["status"], flush=True)
            print("Claims:", len(runs["agentic"]["claims"]), flush=True)

        except Exception as exc:
            # Do not retry a paid approval automatically: a server-side workflow
            # could still be running or have committed its result.
            runs.setdefault("agentic", {})["error_type"] = type(exc).__name__
            runs["agentic"]["status"] = "failed_or_incomplete"
            save(results)
            print("Agentic run failed or timed out:", type(exc).__name__, flush=True)

    print("\nCollected results:", RESULT_PATH.resolve())


def choose(prompt: str, options: set[str]) -> str:
    while True:
        value = input(prompt).strip().lower()
        if value in options:
            return value
        print("Choose:", ", ".join(sorted(options)))


def assessment_note(prompt: str) -> str:
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("Document the reason; for unknowns describe why verification was unavailable.")


def score() -> None:
    results = read_results()
    print("Manual evidence assessment; independently check the source and claim.")
    print("Claim: s=supported, u=unsupported/contradicted, n=not established.")
    print("Citation: v=correct publication identity, i=incorrect, n=not verifiable.")
    print("A valid citation does not automatically support its associated claim.")
    for case in results["cases"]:
        runs = case["runs"]
        methods = [m for m in ("baseline", "agentic") if runs.get(m, {}).get("claims")]
        random.Random(case["question"]).shuffle(methods)
        print("\nQUESTION:", case["question"])
        for method in methods:
            run = runs[method]
            print("\nAnswer:")
            for claim in run["claims"]:
                print("\nClaim:", claim["claim"])
                for ref in claim.get("references", []):
                    print("Reference:", json.dumps(ref, ensure_ascii=False))
                if "assessment" not in claim:
                    claim["assessment"] = choose("Claim assessment [s/u/n]: ", {"s", "u", "n"})
                    claim["assessment_note"] = assessment_note("Reason or independent evidence URL: ")
                    save(results)
                for ref in claim.get("references", []):
                    if "assessment" in ref:
                        continue
                    print("Citation:", ref.get("title"), ref.get("doi"), ref.get("url"))
                    ref["assessment"] = choose("Citation identity [v/i/n]: ", {"v", "i", "n"})
                    ref["assessment_note"] = assessment_note("Reason or verified source URL: ")
                    save(results)
    print("\nAssessments saved:", RESULT_PATH.resolve())


def summary() -> None:
    results = read_results()
    # Only compare paired cases with a completed baseline and an agentic report.
    pairs = [
        case for case in results["cases"]
        if case["runs"].get("baseline", {}).get("status") == "completed"
        and case["runs"].get("agentic", {}).get("has_report")
    ]
    out: dict[str, Any] = {
        "model": results.get("model"),
        "paired_questions": len(pairs),
        "methodology": "Manual claim and citation judgments; not a formal blinded study. Unknowns are reported separately. Agentic time excludes human approval wait.",
        "metrics": {},
    }

    def percentage(n: int, d: int) -> float | None:
        return round(100 * n / d, 2) if d else None

    for method in ("baseline", "agentic"):
        runs = [case["runs"][method] for case in pairs]
        claims = [c for run in runs for c in run.get("claims", [])]
        citations = [r for c in claims for r in c.get("references", [])]
        assessed_claims = [c for c in claims if c.get("assessment") in {"s", "u", "n"}]
        assessed_citations = [r for r in citations if r.get("assessment") in {"v", "i", "n"}]
        supported = sum(c["assessment"] == "s" for c in assessed_claims)
        unsupported = sum(c["assessment"] == "u" for c in assessed_claims)
        unknown = len(assessed_claims) - supported - unsupported
        valid = sum(r["assessment"] == "v" for r in assessed_citations)
        invalid = sum(r["assessment"] == "i" for r in assessed_citations)
        unverified = len(assessed_citations) - valid - invalid
        times = [r["elapsed_seconds"] for r in runs if isinstance(r.get("elapsed_seconds"), (int, float))]
        tokens = [r["total_tokens"] for r in runs if isinstance(r.get("total_tokens"), (int, float))]
        costs = [r["estimated_cost"] for r in runs if isinstance(r.get("estimated_cost"), (int, float))]
        out["metrics"][method] = {
            "paired_runs": len(runs),
            "runs_with_no_claims": sum(not r.get("claims") for r in runs),
            "run_statuses": [r.get("status") for r in runs],
            "claims": len(claims),
            "claims_assessed": len(assessed_claims),
            "supported_claims": supported,
            "unsupported_claims": unsupported,
            "unknown_claims": unknown,
            "groundedness_percent_assessed": percentage(supported, len(assessed_claims)),
            "unsupported_claim_rate_percent_assessed": percentage(unsupported, len(assessed_claims)),
            "claim_citation_coverage_percent": percentage(sum(bool(c.get("references")) for c in claims), len(claims)),
            "citation_instances": len(citations),
            "citations_assessed": len(assessed_citations),
            "valid_citations": valid,
            "invalid_citations": invalid,
            "unverifiable_citations": unverified,
            "citation_accuracy_percent_resolved": percentage(valid, valid + invalid),
            "mean_execution_seconds": round(sum(times) / len(times), 3) if times else None,
            "total_llm_tokens": sum(tokens) if tokens else None,
            "estimated_cost_usd": round(sum(costs), 8) if costs else None,
        }
    save_json(SUMMARY_PATH, out)
    print(json.dumps(out, indent=2, ensure_ascii=False))
    print("Summary saved:", SUMMARY_PATH.resolve())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["collect", "score", "summary"])
    parser.add_argument("--cases", type=int, choices=range(1, len(QUESTIONS) + 1), default=1)
    args = parser.parse_args()
    if args.mode == "collect":
        collect(args.cases)
    elif args.mode == "score":
        score()
    else:
        summary()
