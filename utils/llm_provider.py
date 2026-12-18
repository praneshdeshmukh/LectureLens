"""One chat interface for LectureLens. Ollama stays local by default."""
from time import perf_counter
import json
import os
from pathlib import Path
from http.client import HTTPSConnection, HTTPException

MODELS = {"gemini": "gemini-3.1-flash-lite", "groq": "llama-3.3-70b-versatile"}
PROVIDER = os.getenv("LLM_PROVIDER", "ollama").lower()
MODEL = os.getenv("LLM_MODEL") or MODELS.get(PROVIDER, "qwen2.5:3b")


class ProviderError(RuntimeError):
    pass


def _post(host, path, headers, body, operation):
    conn = HTTPSConnection(host, timeout=90)
    payload = json.dumps(body).encode()
    started = perf_counter()
    try:
        conn.connect()
        connected = perf_counter()
        conn.request("POST", path, payload,
                     {"Content-Type": "application/json", **headers})
        sent = perf_counter()
        response = conn.getresponse()
        headers_received = perf_counter()
        if response.status != 200:
            hint = {400:"Check model, key and request settings.", 401:"Check your key.",
                    403:"Check API permissions.", 404:"Check model availability.",
                    429:"Quota or rate limit reached. Check your provider dashboard."}
            raise ProviderError(f"HTTP {response.status}. " + hint.get(response.status,"Check provider status."))
        raw = response.read()
        finished = perf_counter()
        data = json.loads(raw)
        usage = (data.get("usageMetadata") or {}) if isinstance(data, dict) else {}
        print(f"LLM {operation} connect={connected-started:.3f}s "
              f"send={sent-connected:.3f}s wait_headers={headers_received-sent:.3f}s "
              f"read={finished-headers_received:.3f}s total={finished-started:.3f}s "
              f"input={usage.get('promptTokenCount', '-')} "
              f"output={usage.get('candidatesTokenCount', '-')} "
              f"thought_tokens={usage.get('thoughtsTokenCount', '-')}", flush=True)
        return data
    except (OSError, HTTPException, ValueError):
        raise ProviderError("Cloud connection or response failed.") from None
    finally:
        conn.close()


def cloud_chat(provider, model, key, messages, structured=False, limit=512):
    if provider not in MODELS or not key:
        raise ProviderError("Missing key or unknown provider.")
    operation = "json" if structured else "generate"
    if any("Determine whether the question can be answered from the context." in m["content"]
           for m in messages if m["role"] == "system"):
        operation = "evidence"
    try:
        if provider == "gemini":
            config = {"maxOutputTokens": max(limit, 512)}
            if structured:
                config["responseMimeType"] = "application/json"
            body = {"generationConfig":config, "contents":[]}
            for msg in messages:
                part = {"parts":[{"text":msg["content"]}]}
                if msg["role"] == "system":
                    body["systemInstruction"] = part
                else:
                    part["role"] = "model" if msg["role"] == "assistant" else "user"
                    body["contents"].append(part)
            result = _post("generativelanguage.googleapis.com",
                           f"/v1beta/models/{model}:generateContent",
                           {"x-goog-api-key":key}, body, operation)
            item = result["candidates"][0]
            if item.get("finishReason") != "STOP":
                raise ProviderError("Gemini did not complete the response.")
            text = "".join(p.get("text","") for p in item["content"]["parts"] if not p.get("thought"))
        else:
            body = {"model":model,"messages":messages,"temperature":0,"max_completion_tokens":limit}
            if structured:
                body["response_format"] = {"type":"json_object"}
            result = _post("api.groq.com", "/openai/v1/chat/completions",
                           {"Authorization":"Bearer "+key},body, operation)
            item = result["choices"][0]
            if item.get("finish_reason") != "stop":
                raise ProviderError("Groq did not complete the response.")
            text = item["message"]["content"]
        if not text.strip() or (structured and not isinstance(json.loads(text),dict)):
            raise ProviderError("Expected a nonempty answer or a JSON object.")
        return {"message":{"content":text}}
    except (IndexError, KeyError, TypeError, AttributeError, ValueError):
        raise ProviderError("Unexpected cloud response format.") from None


def chat(**kwargs):
    if PROVIDER == "ollama":
        import ollama
        try:
            return ollama.chat(**kwargs)
        except (ConnectionError, ollama.ResponseError) as exc:
            raise ProviderError("Ollama request failed. Check the service and installed model.") from exc
    path = os.getenv("LLM_KEY_FILE")
    key = Path(path).read_text().strip() if path else os.getenv(PROVIDER.upper()+"_API_KEY")
    return cloud_chat(PROVIDER, MODEL, key, kwargs["messages"], kwargs.get("format")=="json",
                      kwargs.get("options",{}).get("num_predict",512))
