"""Render the exact request without calling the network or reading credentials."""
import argparse
import json

from reconstruction.generate import ENDPOINT, ROOT, POSITIONS, digest, encode, plan, require


def render(job, directory):
    body = job["body"]
    wire = encode(body)
    system, user = (message["content"] for message in body["messages"])
    evidence = json.loads(user)
    directory.mkdir(parents=True, exist_ok=True)
    prefix = directory / f"{job['position']:06}"
    prefix.with_suffix(".json").write_bytes(wire)
    # Approximate mixed source/JSON content without downloading tokenizer assets.
    length = len(system) + len(user)
    estimate = round(length / 3.5)
    settings = {k:v for k,v in body.items() if k != "messages"}
    files = "\n".join(f"- `{p}` ({len(text.encode())} bytes)" for p,text in evidence["parent_files"].items())
    schema = json.loads(system[system.index('{"student"'):])
    fields = "\n".join(f"- **{name}** requires " + ", ".join(f"`{k}`" for k in keys)
                       for name,keys in schema.items())
    output = f"""# Stage A · position {job['position']} · offline review

Nothing was sent. This is the author request. Keep it private. The adjacent
[{prefix.name}.json]({prefix.name}.json) contains the exact UTF-8 body with no trailing newline.
Only the message content in the two prompt blocks is sent as prompt text.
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

The model is a preview choice. Account access and model compatibility are unverified.
Body length is {len(wire):,} bytes. Body SHA-256 is `{digest(wire)}`.
The approval hash including historical identity is `{job['key']}`.

## Input estimate

Approximately **{estimate:,} input tokens** for {length:,} characters across the two
messages. At 3–4 characters per token the range is {round(length/4):,}–{round(length/3):,}.
This offline heuristic excludes chat framing. The {body['max_completion_tokens']:,}-token
completion ceiling is separate. No usage or cost was incurred.

## Evidence in the user message

The message includes the original commit message, the complete reference diff,
{len(evidence['parent_paths'])} parent paths, {len(evidence['parent_edges'])} parent graph edges and the following
full parent file contents. The path list does not supply the rest of the tree.

{files}

## Expected output

One JSON object with exactly two nested objects. Every field must be a nonblank
string. The API is asked for JSON object mode. The local validator enforces
the field names and checks for some solution leaks. Human review is still required.

{fields}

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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--position", type=int, choices=POSITIONS, required=True)
    parser.add_argument("--model", required=True)
    args = parser.parse_args()
    require(args.model.strip() and args.model != "UNSELECTED", "specify a preview model")
    job = next(j for j in plan(args.model) if j["position"] == args.position)
    print(render(job, ROOT/"preview"), "estimated input tokens")


if __name__ == "__main__":
    main()
