param(
  [string]$PromptFile = "docs/concepts/prompts.jsonl",
  [string]$OutDir = "docs/concepts",
  [int]$Concurrency = 2
)

$ErrorActionPreference = "Stop"

if (-not $env:OPENAI_API_KEY) {
  $env:OPENAI_API_KEY = [Environment]::GetEnvironmentVariable("OPENAI_API_KEY", "User")
}

if (-not $env:OPENAI_BASE_URL) {
  $env:OPENAI_BASE_URL = [Environment]::GetEnvironmentVariable("OPENAI_BASE_URL", "User")
}

if (-not $env:OPENAI_API_KEY) {
  throw "OPENAI_API_KEY is not set. Set it in this shell or as a Windows user environment variable before generating concept images."
}

if (-not $env:OPENAI_BASE_URL) {
  throw "OPENAI_BASE_URL is not set. Set it in this shell or as a Windows user environment variable before generating concept images."
}

$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME ".codex" }
$imageGen = Join-Path $codexHome "skills/.system/imagegen/scripts/image_gen.py"

if (-not (Test-Path -LiteralPath $imageGen)) {
  throw "image_gen.py was not found at $imageGen"
}

python $imageGen generate-batch `
  --input $PromptFile `
  --out-dir $OutDir `
  --model gpt-image-2 `
  --size 2048x1152 `
  --quality high `
  --concurrency $Concurrency `
  --force
