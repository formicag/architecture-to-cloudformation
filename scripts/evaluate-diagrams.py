#!/usr/bin/env python3
import argparse
import base64
import json
import os
import re
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "evaluation/aws-reference-diagrams/manifest.json"
DEFAULT_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
DEFAULT_MODEL = os.getenv("OLLAMA_MODEL", "qwen3-vl:8b-instruct")

OCR_SYSTEM = (
    "You extract readable text and AWS service labels from architecture diagrams. "
    "Return concise JSON only."
)

EXPLAIN_SYSTEM = (
    "You are an AWS Certified Solutions Architect. Explain AWS architecture "
    "diagrams accurately and concisely."
)


def normalise(value):
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def invoke_ollama(base_url, model, messages, num_predict, temperature=0.0):
    payload = {
        "model": model,
        "messages": messages,
        "stream": False,
        "think": False,
        "options": {
            "temperature": temperature,
            "top_p": 1.0,
            "top_k": 20,
            "num_predict": num_predict,
        },
    }
    request = Request(
        f"{base_url.rstrip('/')}/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(request, timeout=900) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        raise RuntimeError(f"Ollama returned HTTP {exc.code}: {exc.read().decode()}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach Ollama at {base_url}: {exc}") from exc

    message = result.get("message", {})
    return message.get("content", "").strip()


def image_message(prompt, image_path):
    encoded = base64.b64encode(image_path.read_bytes()).decode("utf-8")
    return {"role": "user", "content": prompt, "images": [encoded]}


def score_output(output, expected_terms):
    normalised_output = normalise(output)
    hits = []
    misses = []
    for term in expected_terms:
        if normalise(term) in normalised_output:
            hits.append(term)
        else:
            misses.append(term)

    coverage = len(hits) / len(expected_terms) if expected_terms else 0.0
    return {"coverage": coverage, "hits": hits, "misses": misses}


def evaluate_diagram(base_url, manifest_root, diagram, ocr_model, explain_model, args):
    image_path = manifest_root / diagram["file"]
    if not image_path.exists():
        raise FileNotFoundError(
            f"Missing {image_path}. Run scripts/download-eval-diagrams.py first."
        )

    ocr_prompt = f"""
Read this AWS architecture diagram.

Return JSON with these keys:
- title
- detected_services: array of exact AWS service or component labels visible in the image
- groups: array of visual sections or boundaries
- connections: array of important arrows or numbered flows
- uncertain_text: array of labels you are not confident about

Do not invent services that are not visible.
Diagram title: {diagram["title"]}
""".strip()

    ocr_text = invoke_ollama(
        base_url=base_url,
        model=ocr_model,
        messages=[
            {"role": "system", "content": OCR_SYSTEM},
            image_message(ocr_prompt, image_path),
        ],
        num_predict=args.ocr_tokens,
    )

    explanation_prompt = f"""
Use the OCR pre-pass below, then inspect the original image yourself.

<ocr_prepass>
{ocr_text}
</ocr_prepass>

Explain the architecture step by step. Include the main AWS services, visual
groups, and major request or data flows. Be explicit when a label is uncertain.
""".strip()

    explanation = invoke_ollama(
        base_url=base_url,
        model=explain_model,
        messages=[
            {"role": "system", "content": EXPLAIN_SYSTEM},
            image_message(explanation_prompt, image_path),
        ],
        num_predict=args.explain_tokens,
    )

    combined = f"{ocr_text}\n\n{explanation}"
    score = score_output(combined, diagram["expected_terms"])
    return {
        "id": diagram["id"],
        "title": diagram["title"],
        "source_page": diagram["source_page"],
        "source_url": diagram["source_url"],
        "ocr_model": ocr_model,
        "explain_model": explain_model,
        "score": score,
        "ocr_text": ocr_text,
        "explanation": explanation,
    }


def write_report(results, output_dir):
    output_dir.mkdir(parents=True, exist_ok=True)
    summary_path = output_dir / "summary.md"

    lines = [
        "# AWS Reference Diagram Evaluation",
        "",
        "| Diagram | OCR model | Explain model | Coverage | Missing labels |",
        "| --- | --- | --- | ---: | --- |",
    ]
    for result in results:
        score = result["score"]
        missing = ", ".join(score["misses"]) if score["misses"] else "-"
        lines.append(
            f"| {result['title']} | `{result['ocr_model']}` | "
            f"`{result['explain_model']}` | {score['coverage']:.0%} | {missing} |"
        )

        detail_path = output_dir / f"{result['id']}.json"
        detail_path.write_text(json.dumps(result, indent=2) + "\n")

    summary_path.write_text("\n".join(lines) + "\n")
    return summary_path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--ocr-model", default=DEFAULT_MODEL)
    parser.add_argument("--explain-model", default=DEFAULT_MODEL)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--ocr-tokens", type=int, default=1400)
    parser.add_argument("--explain-tokens", type=int, default=1800)
    parser.add_argument("--fail-under", type=float, default=0.0)
    args = parser.parse_args()

    manifest_path = args.manifest.resolve()
    manifest_root = manifest_path.parent
    manifest = json.loads(manifest_path.read_text())
    output_dir = args.output_dir or manifest_root / "results" / (
        f"{args.ocr_model.replace(':', '_')}-to-{args.explain_model.replace(':', '_')}"
    )

    diagrams = manifest["diagrams"]
    if args.limit:
        diagrams = diagrams[: args.limit]

    results = []
    for diagram in diagrams:
        print(f"evaluating {diagram['id']}...", flush=True)
        result = evaluate_diagram(
            base_url=args.base_url,
            manifest_root=manifest_root,
            diagram=diagram,
            ocr_model=args.ocr_model,
            explain_model=args.explain_model,
            args=args,
        )
        results.append(result)
        print(f"  coverage: {result['score']['coverage']:.0%}", flush=True)

    summary_path = write_report(results, output_dir)
    print(f"wrote {summary_path}", flush=True)

    if args.fail_under:
        lowest = min(result["score"]["coverage"] for result in results)
        if lowest < args.fail_under:
            print(f"lowest coverage {lowest:.0%} is below {args.fail_under:.0%}", file=sys.stderr)
            return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
