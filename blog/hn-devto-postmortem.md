# When a Judgment Layer's Self-Reported Fields Lie: What 1,773 Calls Taught Us About Local System-1 Models

*A measurement postmortem of our own published tool (`laya-mcp`) — complete with a 2-minute, zero-dependency Python 3.12 verification suite.*

## Why we ran this benchmark (and the conflict of interest)

We maintain [`laya-mcp`](https://github.com/PerryLink/laya-mcp), a production sidecar and MCP server for the Laya non-autoregressive "System 1" typed-decision model (`noul` / `choice` / `score`). The promise of a small local encoder as a fast judge is compelling: sub-second latency, zero data egress, and deterministic probabilities.

So we ran a controlled characterization study across three judgment layers on a common item set (`llm-jev-laya-bench`). **Full disclosure:** we built one of the systems under test, and the headline negative result is partly about our own tool.

## Four findings that surprised us

1. **Cost is not the binding constraint.** Summing every recorded API artifact across our Tier-3 judgment batteries came to **$0.0808 across 1,773 API calls** (with the n=1,100 calibration battery accounting for $0.0443). At sub-dime evaluation costs, "it's cheaper than an LLM" only holds if the judge doesn't silently fail.
2. **Access-layer self-reported fields cannot be trusted at face value.**
   - *Silent state truncation:* Laya slices oversized states from the end (`st[:room]`) and answers about the surviving prefix at full confidence with zero warning.
   - *Silent option collapse:* On 77-class Banking77, sharing `head_max_len` compresses every option label to ~4 tokens — causing Laya to score **0.225 end-to-end** (0.425 vs Jev's 0.870) while reporting normal confidence.
   - *Confidence is not accuracy:* Normalized entropy stays high on confident wrong answers — the English checkpoint scores **0.000 accuracy on Khmer at 0.952 confidence**.
   - *Silent CPU demotion:* On CUDA OOM, upstream moves the model to CPU fp32 in place permanently and keeps answering 10–15x slower with no flag in the response.
3. **Absence detection is a structural blind spot.** Where a judgment requires noticing that an expected clause, citation, or field is *missing* rather than present, System-1 encoders collapse while the LLM they were meant to guard scores 0.75–0.90.
4. **Heterogeneous judging did not add incremental coverage** over the generator in any of the three task regimes we tested.

## Turning the negative result into runtime guardrails

Instead of burying the negative result, we wired the exact failure thresholds back into `laya-mcp` v0.3:
- Exact tokenizer-backed `laya_plan` preflight with explicit `collapse_risk` (`"none"` / `"elevated"` / `"high"` at `<= 8` tokens/option).
- Explicit absence-detection escalation rules in the bundled `SKILL.md`.
- Device-honesty health surface (`doctor` + silent CPU demotion detection).

## Verify every number in 2 minutes (Python 3.12 stdlib only)

No GPU, no scipy, no pandas, no API keys required:

```bash
git clone https://github.com/PerryLink/llm-jev-laya-bench.git
cd llm-jev-laya-bench
python src/analysis/p28_recompute_all_stats.py
python src/analysis/p30_inventory.py
python paper/verify_all.py
```

All 62 checks (with 14 documented errata in `results/ERRATA.md` and 5 rounds of adversarial audit in `protocol/AUDIT-FINDINGS.md`) are reproducible straight from the repo.
