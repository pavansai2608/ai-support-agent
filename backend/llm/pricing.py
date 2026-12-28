"""List prices in US dollars per million tokens, checked 2026-12-28.

Free-tier calls are not billed; this shows what the same usage would cost on a paid plan.
"""

PRICES: dict[str, tuple[float, float]] = {
    # model: (input, output)
    "openai/gpt-oss-120b": (0.33, 0.71),
    "openai/gpt-oss-20b": (0.17, 0.36),
    "qwen/qwen3.8-27b": (0.80, 4.00),
    "gemini-3.5-flash-lite": (0.30, 2.50),
    "gemini-3.1-flash-lite": (0.25, 1.50),
}


def cost_usd(model: str, input_tokens: int, output_tokens: int) -> float:
    input_price, output_price = PRICES.get(model, (0.0, 0.0))
    return (input_tokens * input_price + output_tokens * output_price) / 1_000_000
