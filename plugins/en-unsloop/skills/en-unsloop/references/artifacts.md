# Leftovers from other tools

This list matters only when revising text that came from other chatbots or writing tools. Such leftovers reveal where a text came from and are removed completely. The check script reads the table and reports every occurrence.

After removing them, check that the remaining links exist and lead to the content they are cited for. A removed source is not replaced with one you looked up yourself or made up. If a source is missing afterward, say so in a note outside the text.

<!-- check:off -->
| Pattern | Source | Note |
|---|---|---|
| `utm_source=chatgpt.com` | ChatGPT | remove the parameter from the link |
| `utm_source=openai` | ChatGPT | remove the parameter from the link |
| `oaicite` | ChatGPT | citation marker |
| `contentReference` | ChatGPT | citation marker |
| `citeturn` | ChatGPT | citation marker |
| `turn0search` | ChatGPT | citation marker |
| `turn0news` | ChatGPT | citation marker |
| `†source` | ChatGPT | older citation marker |
| `[cite:` | Gemini | citation marker |
| `[cite_start]` | Gemini | citation marker |
| `[span_` | Gemini | marker |
| `grok_render_citation_card` | Grok | citation card |
<!-- check:on -->

As of November 2026. The formats change with each version of these tools, so the list is never complete.
