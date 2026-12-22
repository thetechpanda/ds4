#!/usr/bin/env python3
"""Exercise a visible-only Mistral tool continuation with real model output."""
import argparse
import json
import time
import urllib.request


def chat(url, messages, tools, limit):
    payload = {"model": "mistral-5-nano", "messages": messages, "tools": tools,
               "max_tokens": limit, "temperature": 0, "seed": 42, "stream": False}
    req = urllib.request.Request(url + "/v1/chat/completions", data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    start = time.monotonic()
    with urllib.request.urlopen(req, timeout=600) as response:
        result = json.load(response)
    if result.get("error"):
        raise RuntimeError(result["error"])
    choice = result["choices"][0]
    return choice["message"], {"seconds": time.monotonic() - start,
                               "finish": choice["finish_reason"], "usage": result.get("usage", {})}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--lines", type=int, default=1500)
    args = parser.parse_args()
    tools = [{"type": "function", "function": {"name": "lookup_status", "description": "Look up the status for a service by its name.",
                                               "parameters": {"type": "object", "properties": {"service": {"type": "string"}}, "required": ["service"]}}}]
    source = "\n".join(f"func service{i}(x int) int {{ return (x * {i % 97 + 2} + {i % 53}) % 1009 }}" for i in range(args.lines))
    messages = [{"role": "system", "content": "You are a coding assistant. Use the lookup_status tool whenever asked for the status of a service. Do not invent results."},
                {"role": "user", "content": "Here is a source file for context:\n" + source + "\nNow call lookup_status with service 'api'. Do not answer from memory."}]
    message, first = chat(args.url, messages, tools, 1024)
    calls = message.get("tool_calls") or []
    print(json.dumps({"stage": "tool-turn", "tool_count": len(calls), **first}), flush=True)
    if not calls:
        raise RuntimeError("model did not produce a tool call")
    # Deliberately replay only the visible assistant output, omitting any
    # private reasoning returned by the server.
    messages.append({"role": "assistant", "content": message.get("content") or "", "tool_calls": calls})
    for call in calls:
        messages.append({"role": "tool", "tool_call_id": call["id"], "content": "The API service is healthy."})
    _, second = chat(args.url, messages, tools, 64)
    print(json.dumps({"stage": "visible-tool-continuation", **second}), flush=True)


if __name__ == "__main__":
    main()
