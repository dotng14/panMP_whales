#!/usr/bin/env python3
"""Write STEPS.md from a verbose agent trace.txt (+ optional audit jsonl)."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def write_steps(out: Path, store: Path) -> tuple[Path, int, str]:
    trace_path = out / "trace.txt"
    audit = store / "runs" / "dictionary_improvement" / "2023" / "runs.jsonl"
    trace = trace_path.read_text(encoding="utf-8", errors="replace")
    status = (
        "complete"
        if re.search(r'"(?:stored_versions|accepted_versions)"\s*:', trace)
        else "in progress"
    )

    lines = [
        "# Dictionary improvement agent — step log",
        "",
        f"- Run dir: `{out}`",
        f"- Store: `{store}`",
        f"- Audit JSONL: `{audit}`",
        f"- Status: **{status}**",
        "",
    ]

    step = 0
    parts = re.split(r"\n(?==== LLM ===)", trace)
    body_lines: list[str] = []

    for part in parts:
        part = part.strip()
        if not part:
            continue
        if part.startswith("{"):
            body_lines.append("## Seed")
            body_lines.append("")
            body_lines.append("```json")
            m = re.search(r"\{[\s\S]*?\n\}\n", part + "\n")
            if m:
                body_lines.append(m.group(0).rstrip())
            else:
                body_lines.append(part[:2000])
            body_lines.append("```")
            body_lines.append("")
            rest = part[m.end() :] if m else ""
            if "Starting dictionary" in rest or "=== LLM ===" in rest:
                part = rest
            else:
                continue
        if "Starting dictionary" in part and "=== LLM ===" not in part:
            body_lines.append("## Run config")
            body_lines.append("")
            for ln in part.splitlines():
                if ln.startswith("Starting") or ln.startswith("store=") or ln.startswith("audit="):
                    body_lines.append(f"- `{ln}`")
            body_lines.append("")
            continue
        if not part.startswith("=== LLM ==="):
            if "=== LLM ===" in part:
                pre, part = part.split("=== LLM ===", 1)
                part = "=== LLM ===" + part
                if "Starting dictionary" in pre:
                    body_lines.append("## Run config")
                    body_lines.append("")
                    for ln in pre.splitlines():
                        if (
                            ln.startswith("Starting")
                            or ln.startswith("store=")
                            or ln.startswith("audit=")
                        ):
                            body_lines.append(f"- `{ln}`")
                    body_lines.append("")
            else:
                continue

        step += 1
        body_lines.append(f"### Step {step}")
        body_lines.append("")
        body = part.replace("=== LLM ===", "", 1).strip()
        text_lines: list[str] = []
        tool_calls: list[str] = []
        tool_results: list[str] = []
        refine_lines: list[str] = []
        for ln in body.splitlines():
            if ln.startswith("→ tool "):
                tool_calls.append(ln[len("→ tool ") :])
            elif ln.startswith("← "):
                tool_results.append(ln[len("← ") :])
            elif ln.startswith("[refine]"):
                refine_lines.append(ln)
            elif ln.startswith("*** "):
                tool_results.append(ln)
            elif ln.strip():
                if '"accepted_versions"' in ln:
                    break
                text_lines.append(ln)
        if text_lines:
            body_lines += ["**LLM**", "", "\n".join(text_lines).strip(), ""]
        if tool_calls:
            body_lines += ["**Tool calls**", ""] + [f"- `{tc}`" for tc in tool_calls] + [""]
        if refine_lines:
            body_lines += ["**Refine progress**", "", "```"] + refine_lines + ["```", ""]
        if tool_results:
            body_lines += ["**Tool results**", ""] + [f"- `{tr}`" for tr in tool_results] + [""]

    summary = ["## Summary", ""]
    fm = re.search(
        r'"accepted_versions":\s*(\[[^\]]*\]).*?"steps":\s*(\d+).*?"consecutive_rejections":\s*(\d+)',
        trace,
        re.S,
    )
    if fm:
        versions = re.sub(r"\s+", "", fm.group(1))
        summary.append(
            f"- Accepted versions: `{versions}` (steps={fm.group(2)}, rejections={fm.group(3)})"
        )
    else:
        summary.append(f"- Steps so far: {step}")
    summary.append("")

    lines += summary + ["## Steps", ""] + body_lines

    if re.search(r'"accepted_versions"\s*:', trace):
        lines += ["## Final result", ""]
        m = re.search(r'\{\s*"accepted_versions"[\s\S]*?\n\}', trace)
        if m:
            lines += ["```json", m.group(0), "```", ""]
            for i, ln in enumerate(lines):
                if ln.startswith("- Status:"):
                    lines[i] = "- Status: **complete**"
                    break
            status = "complete"

    if audit.is_file():
        lines += ["## Audit events (from runs.jsonl)", ""]
        for raw in audit.read_text(encoding="utf-8").splitlines():
            if not raw.strip():
                continue
            ev = json.loads(raw)
            kind = ev.get("event")
            if kind in {"accept", "reject", "reject_validate"}:
                dec = ev.get("decision") or {}
                lines.append(
                    f"- **{kind}** accepted={dec.get('accepted')} "
                    f"improved={dec.get('improved_metrics')} "
                    f"regressed={dec.get('regressed_metrics')} "
                    f"{dec.get('problem_summary') or ''}"
                )
            elif kind == "tool_result" and ev.get("tool") == "evaluate_and_submit":
                lines.append(f"- evaluate_and_submit → ok={ev.get('result', {}).get('ok')}")
        lines.append("")

    md_path = out / "STEPS.md"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return md_path, step, status


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--store", type=Path, required=True)
    args = p.parse_args()
    md_path, step, status = write_steps(args.out, args.store)
    print(md_path.resolve())
    print("steps", step, "status", status, "bytes", md_path.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
