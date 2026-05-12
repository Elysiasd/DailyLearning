# Concept Art Archive

This folder stores archived visual prompts for the AI Frontier Learning Command Center.

- `prompts.jsonl` is the source of truth for the seven `gpt-image-2` concept prompts.
- The generated PNG results are intentionally not required by the product. The current frontend direction is driven by `docs/product-goal.md` instead of concept art.
- Do not commit API keys, endpoint tokens, or `.env` files.

If concept images are needed again later, generate them from PowerShell:

```powershell
$env:OPENAI_BASE_URL="http://127.0.0.1:55083/v1"
$env:OPENAI_API_KEY="your-local-key"
.\scripts\generate-concepts.ps1
```
