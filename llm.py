"""Free AI providers with automatic rotation. Each needs its key as a GitHub secret;
providers without a key are skipped. When one is out of free quota or busy, the next is used.

Secrets: GEMINI_API_KEY, GROQ_API_KEY, CEREBRAS_API_KEY, MISTRAL_API_KEY,
         CLOUDFLARE_API_TOKEN + CLOUDFLARE_ACCOUNT_ID
"""
import json, os, re, time, urllib.request, urllib.error
from pathlib import Path

CFG = json.loads((Path(__file__).resolve().parent / "config.json").read_text(encoding="utf-8"))
M = CFG.get("ai_models", {})

OPENAI_STYLE = {  # name: (endpoint, key env, default models in order of preference)
    "groq": ("https://api.groq.com/openai/v1/chat/completions", "GROQ_API_KEY",
             M.get("groq", ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3-32b",
                            "meta-llama/llama-4-maverick-17b-128e-instruct", "meta-llama/llama-4-scout-17b-16e-instruct",
                            "moonshotai/kimi-k2-instruct"])),
    "cerebras": ("https://api.cerebras.ai/v1/chat/completions", "CEREBRAS_API_KEY",
                 M.get("cerebras", ["gpt-oss-120b", "llama-3.3-70b", "qwen-3-235b-a22b-instruct-2507"])),
    "mistral": ("https://api.mistral.ai/v1/chat/completions", "MISTRAL_API_KEY",
                M.get("mistral", ["mistral-medium-latest", "mistral-small-latest"])),
    "cloudflare": ("https://api.cloudflare.com/client/v4/accounts/{acct}/ai/v1/chat/completions", "CLOUDFLARE_API_TOKEN",
                   M.get("cloudflare", ["@cf/openai/gpt-oss-120b", "@cf/meta/llama-3.3-70b-instruct-fp8-fast"])),
}
GEMINI_MODELS = M.get("gemini", CFG.get("gemini_models", ["gemini-flash-latest", "gemini-flash-lite-latest"]))
WRITE_ORDER = CFG.get("ai_write_order", ["groq", "cerebras", "mistral", "cloudflare", "gemini"])

exhausted = set()   # providers out of quota for today
stats = {}


class Busy(Exception):
    pass


def _post(url, body, headers, timeout=180):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0 (compatible; ResearchScholarships/1.0)",
                                          "Accept": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def _openai(name, prompt, max_tokens=4000):
    url, key_env, models = OPENAI_STYLE[name]
    key = os.environ.get(key_env)
    if not key:
        raise Busy("no key")
    url = url.replace("{acct}", os.environ.get("CLOUDFLARE_ACCOUNT_ID", ""))
    last = None
    for model in models:
        try:
            body = {"model": model, "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.4, "max_tokens": max_tokens, "response_format": {"type": "json_object"}}
            try:
                data = _post(url, body, {"Authorization": f"Bearer {key}"})
            except urllib.error.HTTPError as exc:
                if exc.code != 400:
                    raise
                body.pop("response_format")  # this model has no strict JSON mode: ask without it
                data = _post(url, body, {"Authorization": f"Bearer {key}"})
            return data["choices"][0]["message"]["content"], f"{name}:{model}"
        except urllib.error.HTTPError as exc:
            msg = exc.read().decode("utf-8", "replace")[:200].replace("\n", " ")
            print(f"    {name}:{model} HTTP {exc.code} {msg}")
            last = exc
            if exc.code == 429:
                if "per minute" in msg or "per_minute" in msg or "TPM" in msg or "RPM" in msg:
                    time.sleep(65)  # free per-minute limit: wait and carry on
                    try:
                        data = _post(url, body, {"Authorization": f"Bearer {key}"})
                        return data["choices"][0]["message"]["content"], f"{name}:{model}"
                    except Exception:
                        pass
                quota_models = locals().get("quota_models", 0) + 1
                continue  # this model's free quota is used up: each model has its own, try the next
            continue  # model missing or rejected: try the next model
    if last is not None and getattr(last, "code", None) == 429:
        raise Busy("quota")
    raise Busy(f"all models failed ({last})")


def gemini(prompt, tools=None, json_mode=False):
    key = os.environ.get("GEMINI_API_KEY")
    if "gemini" in exhausted:
        raise Busy("quota")
    if not key:
        raise Busy("no key")
    body = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.4}}
    if tools:
        body["tools"] = tools
    elif json_mode:
        body["generationConfig"]["responseMimeType"] = "application/json"
    quota = 0
    for model in GEMINI_MODELS:
        for attempt in range(2):
            try:
                data = _post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                             body, {"x-goog-api-key": key}, timeout=240)
                cand = data["candidates"][0]
                text = "".join(p.get("text", "") for p in cand["content"]["parts"])
                return text, f"gemini:{model}"
            except urllib.error.HTTPError as exc:
                msg = exc.read().decode("utf-8", "replace")[:160].replace("\n", " ")
                print(f"    gemini:{model} HTTP {exc.code} {msg}")
                if exc.code in (500, 502, 503, 504):
                    time.sleep(20 * (attempt + 1))
                    continue
                if exc.code == 429:
                    quota += 1
                break
            except (KeyError, IndexError):
                break
            except Exception as exc:  # timeout or network hiccup: try the next model
                print(f"    gemini:{model} {exc.__class__.__name__}")
                break
    if quota:
        exhausted.add("gemini")  # free daily quota used up: don't keep asking today
        raise Busy("quota")
    raise Busy("gemini failed")


def write(prompt, attempt=0):
    """Return (text, provider) from the first free provider that answers.
    A retry (attempt > 0) starts with a different provider than last time."""
    k = attempt % len(WRITE_ORDER)
    for name in WRITE_ORDER[k:] + WRITE_ORDER[:k]:
        if name in exhausted:
            continue
        try:
            text, who = gemini(prompt, json_mode=True) if name == "gemini" else _openai(name, prompt)
            stats[name] = stats.get(name, 0) + 1
            return text, who
        except Busy as b:
            if str(b) in ("quota", "no key") or str(b).startswith("all models"):
                exhausted.add(name)
        except Exception as exc:
            print(f"    {name}: {exc.__class__.__name__}")
    return None, None


def parse_json(text):
    text = re.sub(r"^```(json)?|```$", "", (text or "").strip(), flags=re.M).strip()
    start = min([i for i in (text.find("{"), text.find("[")) if i >= 0], default=-1)
    if start < 0:
        raise ValueError("no JSON")
    end = max(text.rfind("}"), text.rfind("]"))
    chunk = text[start:end + 1]
    try:
        return json.loads(chunk)
    except json.JSONDecodeError:
        chunk = re.sub(r",\s*([}\]])", r"\1", chunk)          # trailing commas
        chunk = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", " ", chunk)  # stray control characters
        return json.loads(chunk, strict=False)
