# 06. Centralized LLM Fallback System

## 1. What is an LLM & What is an LLM Provider?
- **LLM (Large Language Model):** The trained neural AI model that generates text/JSON (e.g., `gemini-2.5-flash` or `llama-3.3-70b-versatile`).
- **LLM Provider:** The cloud API platform/service hosting and serving that model over HTTPS with rate limits, API keys, and billing (in our project: **Google Gemini**, **OpenRouter**, and **Groq**).

---

## 2. How Each Provider Works in This Project

All providers inherit from `BaseLLMProvider` ([base.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/llm/providers/base.py)) and are configured in priority order by `build_provider_specs()` ([config.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/llm/config.py)):

1. **Primary (`priority=1`): Google Gemini** ([gemini_provider.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/llm/providers/gemini_provider.py))
   - Uses LangChain's `ChatGoogleGenerativeAI` with `GEMINI_MODEL` (default `gemini-2.5-flash`) and `max_retries=0` (so `LLMManager` controls all retries centrally).
   - Health check performs a non-billing `GET https://generativelanguage.googleapis.com/v1beta/models`.
2. **First Fallback (`priority=2`): OpenRouter** ([openrouter_provider.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/llm/providers/openrouter_provider.py))
   - Uses LangChain's OpenAI-compatible `ChatOpenAI` pointed at `OPENROUTER_BASE_URL` (`https://openrouter.ai/api/v1`) with `OPENROUTER_MODEL` (default `meta-llama/llama-3.3-70b-instruct`).
   - Health check calls `GET /auth/key` with Bearer token.
3. **Second Fallback (`priority=3`): Groq** ([groq_provider.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/llm/providers/groq_provider.py))
   - Uses LangChain's `ChatGroq` running `GROQ_MODEL` (default `llama-3.3-70b-versatile`).
   - Health check calls `GET https://api.groq.com/openai/v1/models`.

---

## 3. Verified Fallback Flow in `LLMManager` ([llm_manager.py](file:///c:/Users/ACER/Documents/Projects/Multi-Agent%20Investment%20Research%20Assistant/backend/llm/llm_manager.py))

The exact implemented chain is:
```text
Prompt -> LLMManager.generate()
             │
             ▼
   [1. Google Gemini] --(Tenacity retry on transient error: max 2 retries)--> Success? -> Return StandardLLMResponse (fallback_used=False)
             │ Failed with RateLimit / Timeout / Unavailable?
             ▼
   [2. OpenRouter]    --(Tenacity retry on transient error: max 2 retries)--> Success? -> Return StandardLLMResponse (fallback_used=True)
             │ Failed with RateLimit / Timeout / Unavailable?
             ▼
   [3. Groq]          --(Tenacity retry on transient error: max 2 retries)--> Success? -> Return StandardLLMResponse (fallback_used=True)
             │ All providers failed?
             ▼
   Raise AllProvidersFailedError -> FastAPI returns HTTP 503 Graceful Error (no raw secrets/tracebacks)
```

- **Important Smart Exception Rule (Lines 225–242 of `llm_manager.py`):**
  - **Transient errors (`TRANSIENT_ERRORS`):** `LLMRateLimitError` (HTTP 429/quota), `LLMTimeoutError` (`asyncio.wait_for` or `httpx.TimeoutException`), `LLMProviderUnavailableError` (5xx / network drop) → retry up to `LLM_MAX_RETRIES` (default 2) with exponential backoff (`0.5s–2.0s`), then **fall back to the next provider**.
  - **Non-fallback errors (`LLMAuthenticationError` 401/403, `LLMInvalidRequestError` 400/422, `LLMConfigurationError`):** Raised **immediately** without falling back! Why? Because silently switching to OpenRouter when your Gemini API key is invalid or prompt is malformed would hide broken configuration.
- **Unconfigured Providers:** If e.g. Gemini key is unset (`not provider.is_configured`), `LLMManager` logs a warning, skips it, and records `fallback_used=True` if a downstream provider succeeds. If *zero* providers have valid keys, it raises `LLMConfigurationError` upfront.
- **Token Handling:** `extract_token_usage()` extracts `input_tokens`, `output_tokens`, `total_tokens` from LangChain `usage_metadata`/`response_metadata`, keeping unavailable metrics as `None` (`null`), never invented.

---

## 4. How API Keys Are Stored & Protected (`backend/core/config.py` & `logging.py`)
1. Loaded from `.env` via Pydantic `BaseSettings` into **`SecretStr`** fields (`GEMINI_API_KEY`, `OPENROUTER_API_KEY`, `GROQ_API_KEY`, `NEWS_API_KEY`, `TAVILY_API_KEY`, `JWT_SECRET_KEY`).
2. `SecretStr` prints `**********` if printed or serialized, preventing accidental leaks.
3. Placeholder detection (`has_valid_key()`): rejects empty values or placeholders starting with `"your-"`.
4. Log redaction (`get_secret_values()`): feeds all raw secret values to a logging redaction filter so credentials never appear in logs.
5. Frontend isolation: zero `VITE_*` variables hold API keys; `/api/system/info` and `/api/llm/providers` return only booleans (`is_configured: true/false`), never keys.

---

## 5. Crucial Viva Comparisons

| Concept | Definition & Role in This Project |
| :--- | :--- |
| **LLM Fallback** *(Implemented)* | Switching from Primary LLM (`Gemini`) to secondary/tertiary providers (`OpenRouter` → `Groq`) when transient outages, timeouts, or 429 rate limits occur. |
| **Data API Fallback** *(NOT Implemented)* | Switching between external market/news data providers (e.g., `yfinance` → Alpha Vantage, or `NewsAPI` → Finnhub). **Out of scope here:** `yfinance`, `NewsAPI`, and `Tavily` have no fallback chain; if one fails, the agent logs a limitation and continues with partial results. |
| **Load Balancing** *(NOT Implemented)* | Distributing traffic evenly (e.g., round-robin 33%/33%/33%) across multiple active nodes to increase throughput. Our `LLMManager` uses **priority failover** (always tries Priority 1 first), not round-robin load balancing. |
| **Retry Mechanism** *(Implemented inside `LLMManager`)* | Repeating the **same** failed request against the **same** provider (`Tenacity AsyncRetrying`, `stop_after_attempt(LLM_MAX_RETRIES + 1)` with exponential wait `0.5s–2.0s`) for temporary blips before giving up and triggering fallback to the next provider. |
