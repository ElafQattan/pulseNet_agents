import os
import time

import agent
import agentkit as K

PAID = os.getenv("PULSENET_PAID_MODELS", "0" if os.getenv("RENDER") else "1") == "1"
MODELS = [
    {"key": "haiku", "id": "anthropic/claude-haiku-5.5", "label": "Claude Haiku 5.5", "provider": "Anthropic",
     "temperature": None, "note": "98% in the final test"},
    {"key": "luna", "id": "openai/gpt-6-luna", "label": "GPT-6 Luna", "provider": "OpenAI", "temperature": None,
     "note": "100% in the final test, a quarter of the cost"},
    {"key": "gemma", "id": "google/gemma-4-31b-it", "label": "Gemma 4 31B", "provider": "Amazon Bedrock",
     "temperature": None, "note": "87% in the final test, open weights"},
    {"key": "nemotron", "id": "nvidia/nemotron-3-ultra-550b-a55b", "label": "Nemotron 3 Ultra", "provider": "Fireworks",
     "temperature": None, "note": "78% in the final test, open weights"},
    {"key": "free", "id": "free", "label": "Free model", "provider": None, "temperature": None,
     "note": "slow, may switch to a backup model"},
]
THINKING = {"quick": 1024, "deep": agent.REASONING_TOKENS}


def available(m):
    return PAID or m["id"] == "free"


def pick(name=""):
    allowed = [m for m in MODELS if available(m)]
    return next((m for m in allowed if name in (m["id"], m["key"])), allowed[0])


def run_kw(choice, thinking="quick"):
    if choice["id"] == "free":
        return {"model": os.getenv("PULSENET_MODEL") or K.MODEL}
    kw = {"model": choice["id"], "fallbacks": False, "max_tokens": agent.MAX_TOKENS,
          "extra_body": {"usage": {"include": True},
                         "provider": {"order": [choice["provider"]], "allow_fallbacks": False,
                                      "require_parameters": True},
                         "reasoning": {"max_tokens": THINKING.get(thinking, THINKING["quick"])}}}
    if choice["temperature"] is not None:
        kw["temperature"] = choice["temperature"]
    return kw


class Meter:
    def __init__(self, choice, thinking="quick"):
        led = K.LEDGER
        self.choice, self.thinking, self.started = choice, thinking, time.time()
        self.before = (led.input_tokens, led.output_tokens, led.cost, dict(led.models))

    def usage(self):
        led, (inp, out, cost, models) = K.LEDGER, self.before
        return {"model": self.choice["label"], "served_by": [m for m, n in led.models.items() if n > models.get(m, 0)],
                "thinking": self.thinking, "input_tokens": led.input_tokens - inp,
                "output_tokens": led.output_tokens - out, "cost_usd": round(led.cost - cost, 5),
                "seconds": round(time.time() - self.started, 1)}


def usage_line(u):
    served = f" (answered by {', '.join(u['served_by'])})" if u["model"] == "Free model" and u["served_by"] else ""
    return (f"{u['model']}{served} · {u['input_tokens']:,} in / {u['output_tokens']:,} out tokens · "
            f"${u['cost_usd']:.4f} · {u['seconds']:.0f} s")
