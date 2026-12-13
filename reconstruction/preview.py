"""Render the exact request without calling the network or reading credentials."""
import argparse
import json

from reconstruction.generate import ENDPOINT, ROOT, POSITIONS, digest, encode, selected_jobs, options, native


def render(job, directory):
    body = job["body"]
    wire = encode(body)
    system, user = (message["content"] for message in body["messages"])
    evidence = json.loads(user)
    directory.mkdir(parents=True, exist_ok=True)
    prefix = directory / f"{job['position']:06}"
    prefix.with_suffix(".json").write_bytes(wire)
    # Approximate mixed source/JSON content without downloading tokenizer assets.
    length = len(system) + len(user) + len(encode(body["response_format"]).decode())
    estimate = round(length / 3.5)
    settings = {k:v for k,v in body.items() if k != "messages"}
    files = "\n".join(f"- `{p}` ({len(text.encode())} bytes)" for p,text in evidence["parent_files"].items())
    output = f"""# Stage A · position {job['position']} · offline review

Nothing was sent. This is the author request. Keep it private. The adjacent
[{prefix.name}.json]({prefix.name}.json) contains the exact UTF-8 body with no trailing newline.
The schema below is transmitted in response_format.
The HTTP client adds transport headers and reads the bearer credential at runtime.

```http
POST {ENDPOINT}
Content-Type: application/json
Authorization: Bearer [omitted]
```

## Body settings outside messages

```json
{json.dumps(settings, indent=2)}
```

The requested model is GPT-6.3 Astra. Project access is unverified.
Assistance is {job["assistance"]}. Reviewed Encyclopedia enrichment is {"enabled" if job.get("enrichment") else "disabled"}.
Body length is {len(wire):,} bytes. Body SHA-256 is `{digest(wire)}`.
The approval hash including historical identity is `{job['key']}`.

## Input estimate

Approximately **{estimate:,} input tokens** for {length:,} characters across the two
messages and compact response format. At 3–4 characters per token the range is {round(length/4):,}–{round(length/3):,}.
This offline heuristic excludes chat framing. The {body['max_completion_tokens']:,}-token
completion ceiling is separate. At Standard rates, estimated uncached input costs
USD {estimate*8/1e6:.4f}. The full completion allowance would add USD {body["max_completion_tokens"]*40/1e6:.4f}.
No usage or cost was incurred.

## Evidence in the user message

The message includes the original commit message, the complete reference diff,
{len(evidence['parent_paths'])} parent paths, {len(evidence['parent_edges'])} parent graph edges and the following
full parent file contents. The path list does not supply the rest of the tree.

{files}

## Expected output

The strict schema above separates the developer request from private verification.
Every acceptance ID must have one corresponding private check. The model recommends
accept, revise or hold. Only accept enters the human review queue. No output is
automatically released.

## Exact system message

```text
{system}
```

## Exact user message

The following JSON text is the literal user message including a final newline.
The JSON wire body escapes this text once more.

```json
{user}```
"""
    output += "\n## Decoded source for reading\n\nThis appendix repeats evidence already in the user message. It is outside the request.\n"
    output += f"\n### Reference change\n\n{evidence['message']}\n\n```diff\n{evidence['diff']}\n```\n"
    for path, text in evidence["parent_files"].items():
        output += f"\n### `{path}`\n\n```python\n{text}\n```\n"
    prefix.with_suffix(".md").write_text(output, encoding="utf-8")
    return estimate


def render_native(job, directory):
    request = native.spec(job["body"])
    directory.mkdir(parents=True, exist_ok=True)
    prefix = directory / f"{job['position']:06}"
    raw = request["stdin"].encode()
    prefix.with_suffix(".stdin.txt").write_bytes(raw)
    prefix.with_suffix(".schema.json").write_text(json.dumps(request["schema"]))
    prefix.with_suffix(".json").write_bytes(encode(request))
    estimate = round((len(request["stdin"]) + len(json.dumps(request["schema"]))) / 3.5)
    prefix.with_suffix(".md").write_text(f"""# Position {job['position']} · native Codex pilot

Offline preparation only. No authorization, model turn or paid fallback.
Use a fresh temporary directory and one ephemeral process per assignment.
The login must be ChatGPT. Requested model is GPT-6.3 Astra with medium reasoning.
Assistance is {job['assistance']}. Encyclopedia enrichment is {"enabled" if job['enrichment'] else "disabled"}.
The native CLI supplies its own system context. The author instructions below
are part of stdin. The schema is a separate file passed to the CLI.

Estimated {estimate:,} tokens for stdin and schema at 3.5 characters per token.
CLI framing and reasoning are additional. No API price is applied.
Request key `{job['key']}`. Stdin SHA-256 `{digest(raw)}`.

## Argument vector

```json
{json.dumps(request['argv'],indent=2)}
```

## Required output

```json
{json.dumps(request['schema'],indent=2)}
```

## Exact stdin

```text
{request['stdin']}```
""")
    return estimate


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--position", type=int, choices=POSITIONS, required=True)
    options(parser)
    args = parser.parse_args()
    job, = selected_jobs(args)
    if args.backend == "codex":
        estimate = render_native(job, ROOT/"preview"/"codex")
    else:
        estimate = render(job, ROOT/"preview")
    print(estimate, "estimated input tokens")


if __name__ == "__main__":
    main()
