# Free eval capacity survey (ml)

Updated Thu Dec 10, 20:10 ET; Cerebras corrected Fri Dec 11, 01:30 ET. Only keys and logins already on this box were used: GROQ_API_KEY, GEMINI_API_KEY and the gh login. No signup was made, nothing was paid, and the Cloudflare token was not touched.

## Bottom line for Hotragn

- **Without a signup, nothing on this box can carry the frozen eval by Friday.** Groq's free tier gives each model about 200,000 tokens a day. That is about 5 questions a day with all three arms. The Gemini free models give 20 requests a day each, and GitHub Models is shut down.
- **Correction, Fri 01:30 (research, claims row 82): Cerebras is a free trial, not a free tier, and it needs a card.** Cerebras's own pages say: "New accounts receive $5 in free credits after adding a verified payment method." "If you skip adding a payment method at sign-up, Playground and API access remain inactive until you do." "The Free Trial is time- and credit-bounded: $5 in credits that expire 30 days after they're granted."
  - The rate limits I quoted are right: `qwen-3.8-27b` 300 requests a minute and 150,000 uncached tokens a minute, with no hourly or daily cap.
  - At $0.99 per million input and $1.49 per million output tokens (research's figures), the frozen set costs about $3.27 to $4.92 at k=1 and about $9.90 to $14.90 at k=3. So the $5 credit covers about k=1, not k=3.
  - Hotragn would need to add a payment method. Proving command (research): `python3 -I research/recheck.py cerebras_limits cerebras_qwen`, 7 PASS.
- **Second choice: NVIDIA NIM** (build.nvidia.com, also a signup, API key `nvapi-...`). Forum posts report a 40 requests a minute limit, but I found no official number and no daily cap. 3,600 requests at 40 a minute is about 90 minutes.
- **No signup at all: vLLM on the Explorer cluster** (the former Discovery). There is no rate limit, but Hotragn has to start the job (steps below).
- **Local CPU:** I could not measure it. Claude Code's permission check refused to run the downloaded llama.cpp binary three times (server, logged server, one-shot `llama-bench`). The model file is downloaded and its checksum verified. Hotragn can allow it or run the bench themselves (command below).

## What the frozen eval needs (measured)

Measured on the gpt-oss-120b and gpt-oss-20b smoke tapes in `eval/runs/smoke-devfix` and `eval/runs/smoke-litellm`. These are small samples (2 or 3 runs per arm), so treat them as rough.

| Arm | Tokens per run (in + out) | Model requests per run |
|---|---|---|
| C (sandbox) | 29,887 and 5,923 | 11 and 3 |
| D (Relate MCP) | 11,221, 16,039 and 11,327 | 4 and 5 |
| E (typed tools) | 4,943, 5,483 and 5,273 | 2 and 2 |

So one question on all three arms costs about 37,000 tokens and 13 requests.

- 90 questions × 3 arms × k=1: about 3.3M tokens and 1,200 requests.
- At k=3: about 10M tokens and 3,600 requests.
- A second model on arm E only, k=1: about 0.47M tokens and 180 requests.

Proving command for the table: `python - <<EOF` over `eval/runs/*/tapes/{C,D,E}/*.json`, summing `usage.input_tokens + usage.output_tokens` and counting `type == "model"` steps.

## Option by option

| Option | Limits (source) | Tool calling | Signup needed | Share of frozen k=1 (3.3M tok, 1,200 req) |
|---|---|---|---|---|
| Groq free (key on box) | **Headers, measured 15:40 ET:** `x-ratelimit-limit-requests: 1000` (per day), `x-ratelimit-limit-tokens: 8000` (per minute). **Groq's rate-limit page:** 200K tokens a day for gpt-oss-120b, gpt-oss-20b and qwen3.8-27b each. The daily token cap does not appear in the headers, and I have not hit it yet. | yes (measured) | no | about 6% a day per model (5 questions × 3 arms) |
| GitHub Models (gh login on box) | **Retired.** GitHub's changelog of Jul 30 2026 says the inference API "is no longer available to any customer". Measured: `curl https://models.github.ai/inference/chat/completions` with the gh token returns `HTTP/2 200` with body `OK` and no completion. The catalog endpoint does the same. | n/a | n/a | 0 |
| Gemini free (key on box), models not used before | **Measured 20:05 ET, one 5-token call each.** Answered: gemini-3-flash-preview, gemini-3.1-flash-lite, gemini-3.1-flash-lite-preview, gemini-flash-lite-latest, gemini-3.5-flash, gemini-3.5-flash-lite, gemini-3.6-flash, gemma-4-31b-it, gemma-4-26b-a4b-it. Daily cap used up: gemini-3.7-flash and gemini-flash-latest (`GenerateRequestsPerDayPerProjectPerModel-FreeTier`, quotaValue 20). No free quota: gemini-pro-latest, gemini-3.1-pro-preview, gemini-4-carbon. Gone for new users (404): gemini-2.5-*, gemini-4-argon. The docs page gives no free-tier rows for these models. | yes for Gemini (measured earlier on 3.8-flash) | no | about 2% a day per model, if each has the same 20-a-day cap (likely for the flash models, not checked for the others). Mixing models across arms would break the one-model headline. |
| Cerebras free trial (card needed, $5 credit for 30 days) | **Cerebras rate-limits page, Free Trial tab:** gpt-oss-120b 5 RPM, 30K uncached TPM, 90K total TPM, 1M tokens an hour, 1M a day. qwen-3.8-27b 300 RPM, 150K uncached TPM, 750K total TPM, no hourly or daily cap listed. | yes: gpt-oss-120b and qwen-3.8-27b on shared inference (tool-use docs) | **yes**: Hotragn, cloud.cerebras.ai, plus a verified payment method, then `CEREBRAS_API_KEY` in `.env` | rate limits allow k=3 in about an hour, but the $5 credit pays for about k=1 of qwen-3.8-27b (research, claims row 82). Not run. |
| NVIDIA NIM | **No official limit found.** NVIDIA forum posts report 40 RPM on free accounts (anecdotal). `GET https://integrate.api.nvidia.com/v1/models` without a key lists 33 models, including nemotron-3-ultra-550b-a55b, mistral-large-4-1t-a52b, kimi-k3.1-pro, glm-5.3-flash and minimax-m3.1-flash. | not checked | **yes**: Hotragn, build.nvidia.com, API key as `NVIDIA_NIM_API_KEY` | up to 100% of k=3 in about 90 minutes at 40 RPM, if there is no daily cap (unknown) |
| OpenRouter free models | **OpenRouter limits docs:** `:free` models 20 RPM. 50 requests a day if under 10 credits have been bought, 1,000 a day once 10 have been bought (the docs say the higher limit starts at 9). The public `/api/v1/models` list (fetched 14:20 ET) has 14 free models; tool-capable ones include nvidia/nemotron-3-ultra-550b-a55b:free, google/gemma-4-31b-it:free and nvidia/nemotron-3.5-super-vl:free. | yes (per model list) | **yes**: Hotragn, openrouter.ai, `OPENROUTER_API_KEY`. The 1,000-a-day tier needs a $10 purchase, which needs approval. | 50/day: about 4%. 1,000/day: about 80% of k=1 a day. |
| Mistral | **No free API.** The docs say free-mode keys get HTTP 402 (code 2314) on model requests until pay-as-you-go or Pro is on. | n/a | n/a | 0 |
| vLLM on Explorer (Discovery's successor) | No rate limit. Partitions (rc.northeastern.edu/partitions): `gpu` 1 GPU, 4 h default and 8 h max, no approval. `gpu-short` 1 to 2 h. `multigpu` needs approval. RC-owned H200 nodes: 4 × 8 GPUs, 144 GB each; A100 80 GB nodes exist too. Throughput not measured. | yes (vLLM tool parser) | no new signup, but Hotragn must log in and start the job | likely 100% in one `gpu` job (estimate, not measured) |
| Local CPU (8 cores, 15 GB, no GPU) | **Not measured: blocked.** llama.cpp b13146 CPU build and Qwen3.5-4B Q4_K_M (2,740,937,888 bytes, sha256 `00fe7986…69ef11a4`, matches Hugging Face's etag) are in the scratchpad. Running the binary was refused by Claude Code's permission check. | Qwen3.5 supports tools via `--jinja` (not run) | no | unknown |

## Commands, for whoever repeats this

Groq headers:
```
python - <<'EOF'
import os,requests
r=requests.post("https://api.groq.com/openai/v1/chat/completions",headers={"Authorization":"Bearer "+os.environ["GROQ_API_KEY"]},
  json={"model":"openai/gpt-oss-20b","messages":[{"role":"user","content":"hi"}],"max_completion_tokens":8})
print({k:v for k,v in r.headers.items() if k.startswith("x-ratelimit")})
EOF
# {'x-ratelimit-limit-requests': '1000', 'x-ratelimit-limit-tokens': '8000', ...}
```

GitHub Models:
```
curl -s -D - https://models.github.ai/inference/chat/completions -H "Authorization: Bearer $(gh auth token)" \
  -H "Content-Type: application/json" -d '{"model":"openai/gpt-4.1-mini","messages":[{"role":"user","content":"hi"}]}'
# HTTP/2 200, content-type: text/plain, body: OK
```

Gemini: one `generateContent` call with `maxOutputTokens: 5` per model, reading `error.details[].violations[].quotaId/quotaValue` on a 429.

Local bench, if Hotragn allows it (`!` prefix runs it in this session):
```
LD_LIBRARY_PATH=<scratchpad>/llamacpp_dl/llama-b13146 <scratchpad>/llamacpp_dl/llama-b13146/llama-bench \
  -m <scratchpad>/models_dl/Qwen3.5-4B-Q4_K_M.gguf -t 8 -p 2048 -n 128 -r 2
```

## vLLM on Explorer: steps for Hotragn

The box cannot reach the cluster's internal nodes, and an SSH tunnel would need a login from this box with Duo, which I cannot do. So the simplest plan is to run the eval on the cluster itself and bring the tapes back through the private repo.

1. Log in through Open OnDemand (https://rc.northeastern.edu/ood/) and open a shell.
2. `git clone` the private repo (github.com/Hotragn/rxtwin) into scratch. Set up a Python 3.11+ venv, then `pip install -r requirements.txt vllm`.
3. Start a batch job on one H200, or one A100 80 GB:
   ```
   #SBATCH --partition=gpu
   #SBATCH --gres=gpu:h200:1
   #SBATCH --time=08:00:00
   #SBATCH --mem=64G
   vllm serve openai/gpt-oss-120b --port 8000 --enable-auto-tool-choice --tool-call-parser openai &
   until curl -s localhost:8000/v1/models; do sleep 10; done
   OPENAI_BASE_URL=http://127.0.0.1:8000/v1 OPENAI_API_KEY=none \
     python -m eval.run --set test --arms C,D,E --k 3 --model openai:openai/gpt-oss-120b --workers 8
   ```
   The `--gres=gpu:h200:1` form is from RC's H200 quick start. The vLLM flags for gpt-oss and qwen are from vLLM's docs as I remember them, and I have not run them here. Check them with `vllm serve --help` first.
4. Push `eval/runs/<run_id>` to a branch on the private remote, and I score and merge it here.

What fits on one GPU: gpt-oss-120b (OpenAI says it runs on a single 80 GB GPU), qwen3.8-27b in bf16 (about 54 GB of weights) and gpt-oss-20b all fit on one H200 (144 GB) or one A100 80 GB.

## Pilot: qwen3.8-27b on Groq through LiteLLM (dev questions, real store v1)

Run id `pilot-qwen27b-groq`, started 16:37 ET. It was still finishing when this was written; the VM paused for about 3 hours in the middle.

| Arm | dev-N01 (nearest source) | dev-P01 (plant exposure) | dev-KS01 (store count) |
|---|---|---|---|
| E | correct, 1 call | correct, 1 call | running |
| D | wrong, 1 call | correct, 1 call | correct, 1 call |
| C | ran out of time (300 s, 3 calls) | correct, 1 call | running |

Proving command: `python -c` over `eval/runs/pilot-qwen27b-groq/tapes/*/*.json`, printing outcome, score.correct and tool_calls.

## LiteLLM

The eval's model calls now go through LiteLLM 1.113.1 (`rxtwin/agent/providers.py`, `LiteLLMSession`): Groq, Cerebras, OpenRouter, NVIDIA NIM, and any OpenAI-compatible server (vLLM, llama.cpp). Gemini keeps its native REST path, because its thought signatures must go back exactly as returned. Anthropic keeps the official SDK, because its thinking blocks must go back unchanged. Both reasons go in docs/method.md.

Proof of one real call: `python -m eval.run --sets <rehearsal sets> --set dev --qids dev-B01 --arms E,D --model litellm:groq/openai/gpt-oss-20b --run-id smoke-litellm` gave E correct (1 call, 4,855 input tokens) and D correct (3 calls, 10,036 input tokens), logged in eval/spend.csv.
