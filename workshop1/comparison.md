# Workshop 1: Comparison of the Two Runs

## Summary

**Run B retained the main recommendation and ended with a smaller context, but these recordings do not demonstrate a large cost reduction or the effects of compaction.** Both final evaluations cover all five requested sections. Run B is more specific in some technical areas and retains some pricing numbers, but its alternatives analysis is narrower.

| Dimension | Observed result |
|---|---|
| Context growth | Run B ends at 13,634 tokens versus 15,787 for Run A: 13.6% lower. It is not lower at every turn. |
| Task completion | Both deliver coherent five-section evaluations and broadly agree on the adoption decision. Neither is fully source-auditable. |
| Rough input-cost proxy | Run B is 1.7% lower using one context reading per substantive turn, not 2-3x cheaper. Actual billed usage is unavailable. |
| Failure modes | No explicit retrieval or encoding failure appears. Run B successfully appears to read two offloads, but other sources remain unauditable. No compaction event occurs. |

## Evidence and interpretation

- **Run A:** [response1.txt](response1.txt), showing a context threshold of 10,000,000 tokens and no offloading notices.
- **Run B:** [response2.txt](response2.txt), showing a threshold of 60,000 tokens and five offloading notices.
- Final evaluations begin at response1.txt line 517 and response2.txt line 580.
- The six substantive user prompts match in intent: readiness, migration, cost, operations, alternatives, and synthesis.

These are complete console transcripts supplied for comparison, not separate source dumps or itemized API usage reports. No separate evaluation files or observation notes were supplied. Absence of an offloading notice in A is consistent with the baseline setup, but does not independently establish its precise configuration.

Quoted prices below are **claims made by the runs**, not independently verified current cloud prices. This analysis compares their consistency, completeness, and traceability rather than validating a Kubernetes purchasing decision.

## 1. Context growth

### Recorded growth chart

Use the context display following each substantive turn. Run A repeats 14,847 after an empty input at lines 512-513; count that once, since the empty input is not a new model turn.

| After turn | Topic | Run A context | Run B context | B minus A |
|---|---|---:|---:|---:|
| 1 | Team readiness | 5,269 | 6,232 | +963 |
| 2 | Migration complexity | 7,268 | 6,966 | -302 |
| 3 | Cost | 9,683 | 11,448 | +1,765 |
| 4 | Operational overhead | 11,648 | 12,195 | +547 |
| 5 | Alternatives | 14,847 | 12,906 | -1,941 |
| 6 | Final synthesis | 15,787 | 13,634 | -2,153 |

Source readings: A lines 101, 191, 284, 369, 511, and 814; B lines 121, 259, 350, 479, 576, and 915.

| Transition | Run A increase | Run B increase |
|---|---:|---:|
| Turn 1 to 2 | 1,999 | 734 |
| Turn 2 to 3 | 2,415 | 4,482 |
| Turn 3 to 4 | 1,965 | 747 |
| Turn 4 to 5 | 3,199 | 711 |
| Turn 5 to 6 | 940 | 728 |

### What the curve actually shows

Run A rises throughout. Run B also rises throughout, but has smaller increments in four of the five measured transitions. Its cost-research turn is the exception: it adds 4,482 tokens, versus A's 2,415.

From the first recorded reading to the last, A grows by **10,518 tokens**, while B grows by **7,402 tokens**, a **29.6% smaller increase over that interval**. This is not a full-session savings measure because their first readings already differ.

Before synthesis, B is **13.1% smaller**; at the final reading, it is **13.6% smaller**. That is useful additional headroom, but not a dramatically flat curve.

### Why offloading did not make B uniformly smaller

The research trajectories differ despite matching user prompts:

| Research turn | A web searches | B web searches | B full-output reads |
|---|---:|---:|---:|
| Readiness | 1 | 2 | 1 |
| Migration | 1 | 0 | 0 |
| Cost | 1 | 3 | 1 |
| Operations | 1 | 0 | 0 |
| Alternatives | 1 | 0 | 0 |
| **Total** | **5** | **5** | **2** |

B offloads five search outputs, with notices reporting **1,500 + 1,244 + 1,153 + 1,283 + 1,226 = 6,406 tokens** removed from those individual tool responses. These counts use the offloader's character-based approximation, not the model tokenizer.

However, B reads back one readiness output and one cost output in full. Those reads reintroduce content alongside the retained head/tail snippets. This is appropriate retrieval behavior, but it offsets some of the initial savings and adds model calls. The 6,406-token figure is therefore **gross offloading, not net final-context or billed-token savings**.

B's small later increments also coincide with turns that make no new searches. The difference cannot be attributed solely to offloading.

### Compaction

**Neither transcript contains a compaction event or a context drop.** B never approaches its 60,000-token threshold. The experiment demonstrates offloading and selective read-back; it does not demonstrate summary quality, information loss from compaction, or post-compaction recovery.

The displayed context is the latest model request's prompt-token count, not a continuous measurement of the message list. In particular, a final assistant answer is not included in its own request's prompt count.

## 2. Task completion: did the mechanisms hurt the result?

### Final evaluation comparison

| Section | Run A | Run B | Assessment |
|---|---|---|---|
| Team readiness | Explicit CI/CD, automated testing, rollback, on-call, platform ownership, and Kubernetes concepts. Calls out 1-5 engineer teams. | More structured ownership questions, incident process, application resilience, scanning, secrets, and access controls. | Comparable coverage. A is clearer on testing prerequisites; B is stronger on ownership and security detail. |
| Migration complexity | Covers object mappings, state, networking, deployment tooling, and limitations of Kompose. Recommends a non-critical pilot. | Adds startup-ordering/retry concerns, resource behavior, disruption budgets, and an explicit phased migration recommendation. | Comparable and coherent. B adds useful operational detail; A retains conversion-tool caveats missing from B. |
| Cost | Strong TCO argument but drops all specific dollar estimates from its research answer. | Retains EKS/GKE estimates of about $73/month per cluster and an AKS pricing claim, but reduces other estimates to broad ranges. | B better preserves numeric specificity, but neither supplies a reproducible 5-20-service budget. Pricing claims need validation. |
| Operational overhead | Broad coverage of upgrades, certificates, networking, state, observability, rollouts, and capacity. Explicit about self-hosted control-plane/etcd work. | Broad coverage plus clearer SLO, disruption-budget, admission, and troubleshooting categories. | Comparable. Differences are emphasis rather than demonstrated forgetting. Managed versus self-managed responsibilities could be separated more clearly in both. |
| Alternatives | Includes Render, Railway, Fly.io, ECS/Fargate, Cloud Run, Azure Container Apps, Nomad, Swarm, and Compose. | Includes Render, Fly.io, Railway, Heroku, DigitalOcean App Platform, Cloud Run, Compose/VMs, and managed application dependencies. | B is not equivalent in breadth: it omits ECS/Fargate, Azure Container Apps, Nomad, and Swarm, while adding other options. |

### Specificity and consistency with earlier research

**Run A's cost detail is lost during synthesis.** Its research answer gives approximately $0.10/hour or $73/month for a control plane, $1.5k-$1.8k/month for a small managed setup including labor, and roughly $2.2k/month or more for self-hosted TCO. The final evaluation retains the argument but none of those numbers.

**Run B retains some numbers but loses others.** Its cost research gives:

- Approximately $73/month for EKS and GKE Standard control planes.
- Approximately $450-$650/month for three nodes.
- Approximately $2,140-$2,550/month for about twenty nodes, before add-ons.
- An estimate of 20-40% of an engineer's time for self-hosting.

Its final document retains the control-plane prices but omits the node ranges and staffing percentage. A's labor-inclusive TCO and B's infrastructure-oriented figures have different scopes, so they are **not directly contradictory or directly comparable**.

B also repeats the claim that AKS control planes are "often free in standard tiers." The transcript does not substantiate the tier distinction; it should be checked against the exact provider tier, region, and pricing date before use. A's broad grouping of EKS/GKE/AKS under a common control-plane price likewise lacks provider-specific qualification. Neither transcript exposes enough underlying search evidence to certify these statements.

The migration recommendations in both final documents remain consistent with their earlier answers: migration is more than YAML conversion, state is difficult, and a gradual rollout is safer. No clear reversal is visible.

### Outcome

**B is comparable in overall decision usefulness, not identical in completeness.** Both advise against premature Kubernetes adoption, prefer simpler managed options for small teams, and favor managed Kubernetes over self-hosting when Kubernetes is justified.

There is no clear across-the-board quality collapse in B. Nevertheless, its narrower alternatives coverage and both runs' loss of research detail mean this is not evidence that memory savings were entirely free. B's omissions also cannot be blamed on compaction, because none occurred, or confidently on offloading, because the research paths differed.

Neither final evaluation includes inline source links or a reference list. Their "in 2026" claims are therefore difficult to audit from the final deliverable alone. B's alternatives answer was produced without a new search on that turn, making current-adoption claims particularly weakly evidenced in the visible record.

## 3. Cost: rough token accounting

### Workshop-style calculation

Use one recorded reading per substantive turn and the workshop's illustrative **$0.15 per million input tokens**:

```text
Run A = 5,269 + 7,268 + 9,683 + 11,648 + 14,847 + 15,787
      = 64,502 tokens

Run B = 6,232 + 6,966 + 11,448 + 12,195 + 12,906 + 13,634
      = 63,381 tokens

Estimated input cost = token sum / 1,000,000 * $0.15
```

| Metric | Run A | Run B |
|---|---:|---:|
| Six-reading prompt-token proxy | 64,502 | 63,381 |
| Illustrative input cost | $0.00967530 | $0.00950715 |
| Relative proxy cost | 1.018x B | 1.000x B |

**B saves 1,121 tokens in this proxy, or 1.74%, corresponding to $0.00016815.** This does not support a 2-3x cost advantage.

Counting A's duplicate 14,847 reading would instead yield 79,349 tokens and falsely charge an empty input as another request. It is excluded.

### Why this is not a bill

Each research turn may contain multiple model requests. The displayed value captures only the latest prompt-token reading, not the sum of every request in the ReAct loop. In particular:

- Both runs show five searches, but distributed differently.
- B adds two read-back tool calls.
- Both make a `remember` call during synthesis.
- Tool calls require follow-up model requests whose usage is not individually recorded here.
- Output-token costs, cached-input pricing, provider/model rates, and tool-service charges are omitted.
- There is no recorded exit/consolidation sequence to include.

The $0.15 rate is the workshop assumption, not a verified rate for the Azure deployment used in these runs. **Actual total cost and its ratio cannot be established from these transcripts.**

The stronger measured result is the **13.6% smaller final prompt**, which could reduce costs on subsequent comparable turns. It is not a measured full-session billing reduction.

## 4. Failure modes: what broke?

### Run A

- **No explicit runtime failure is recorded.**
- **Synthesis loses useful numbers:** the final cost section is more generic than its research answer, despite retaining full tool outputs.
- **Some researched alternatives disappear:** Encore appears in the alternatives research but not in the final evaluation. This demonstrates that omission can happen without offloading.
- **Weak provenance:** searches are visible, but their results and final source citations are not.
- **No clear contradiction or progressive late-section collapse:** recommendations remain consistent, and later sections are still substantial.

### Run B

- **No failed offload or failed read is recorded.** Two `read()` calls target paths previously announced by offloading notices; the run continues normally. The actual read payloads are not printed, so this is evidence of apparent successful retrieval, not a byte-for-byte verification.
- **No misrouting to `recall()` is visible.** It uses `read()` for offloaded session content, which is the intended route.
- **Read-back partially cancels savings:** retrieving full outputs is useful, but they then coexist with the head/tail already retained.
- **Three offloads are not visibly read back:** this may be sufficient if the retained snippets contain the needed facts. Without source payloads, it is impossible to determine whether plausible-but-wrong details came from incomplete snippets.
- **Less fresh research coverage:** migration, operations, and alternatives have no new searches. That changes both context growth and the evidentiary basis of the answers.
- **Narrower final alternatives coverage:** meaningful options in A are absent from B, though B adds others. This is an observable difference, not proof of an offloading bug.
- **No compaction failure can be assessed:** summarization never ran.

The Unicode offloader failure discussed separately is **not present in either supplied transcript** and should not be counted as an observed failure of these runs.

## 5. Reflections based on these observations

### 1. When would I enable each mechanism?

**Offloading:** I would enable it for sessions with repeated large search results, command logs, or document dumps, especially when only a small portion will be needed later. Here, five outputs triggered offloading and B ended with 13.6% less context without losing the overall recommendation. That is a useful result, even though read-back and different research paths prevent a clean causal measurement.

I would avoid aggressive offloading for small results or tasks requiring repeated access to most of each source. B read two outputs back in full: when that is common, retrieval friction, duplicated snippets, and additional model calls can erase the benefit. The right objective is useful information retained per token, not the number of offloading events.

**Compaction:** I would enable it as a safety mechanism for long conversations that accumulate older, largely settled work. A summarization call is worth considering when its cost can be amortized over enough future calls with a smaller prompt, or when continuing otherwise risks exhausting the model's usable context.

I would not force compaction in these particular six-turn runs. Both stay below 16k recorded prompt tokens, neither approaches B's 60k threshold, and the final task depends on earlier research. Summarizing just before synthesis could introduce information loss without much opportunity to recover the summarization cost.

A practical break-even model is: expected future input-token savings must exceed the summarization request's input and output cost, any retrieval overhead, and the quality risk of compressing facts. These transcripts do not provide enough usage data to calculate that break-even point.

### 2. Which mechanism would I keep for a 30k-token session budget?

**For this observed workload, I would keep offloading.** It is the only mechanism demonstrated here, and it preserves complete source outputs on disk rather than requiring an immediate lossy summary. B's final context is 13,634 tokens, so automatic compaction would not have been necessary to keep an individual prompt below 30k.

However, "30k tokens" needs a precise definition:

- **A 30k active-context ceiling:** offloading looks sufficient for these runs, with headroom. It cannot guarantee that a much longer conversation stays below the ceiling because user and assistant messages still accumulate.
- **A 30k cumulative session allowance:** neither six-reading proxy fits; A is 64,502 and B is 63,381 before accounting for omitted requests. These data do not show that either mechanism alone would make the full session fit. A smaller model-call budget, fewer searches, shorter responses, or an earlier stop would also be needed.

I would instead favor compaction for a long dialogue dominated by accumulated conversation rather than large tool outputs. That is a workload-based argument, not a result established by this experiment.

### 3. Did head/tail snippets produce unjustified confidence?

**The transcripts do not prove this failure occurred.** B makes confident claims and does not read back three of its five offloads, but the snippets and original search payloads are not included. It is therefore impossible to attribute a particular statement to incomplete evidence. The questionable AKS tier wording is a reason to verify sources, not proof of an offloading-induced error.

I would nevertheless expect this risk to increase in source-sensitive work, such as legal citation checking or medical reference synthesis, where one omitted qualification can change the conclusion. For those workloads I would:

1. Require retrieval of the relevant source passage before presenting an exact quote, citation, numerical claim, or consequential recommendation.
2. Keep source identifiers and locators in the retained snippet, not just arbitrary text from its beginning and end.
3. Distinguish "source located" from "source inspected" in the tool results or evidence ledger.
4. Prompt the agent to disclose when it has only seen a truncated result and to avoid filling gaps with confident inference.
5. Test retrieval on adversarial examples where the important exception is in the omitted middle.

Lowering the offload threshold alone is not the answer: it truncates more outputs and can increase this risk. For critical, reasonably small sources, retaining more content or exempting that tool may help. For very large sources, targeted retrieval with mandatory evidence checks is preferable to blindly reading everything back.

### 4. What other metrics should be visible?

The current display is useful, but a single latest-prompt reading hides much of the cost and retrieval behavior. I would prioritize:

| Metric | Why it would help here |
|---|---|
| Cumulative input/output tokens and model-call count | Distinguishes the six-reading proxy from actual ReAct-loop usage. |
| Estimated spend using the selected deployment's rates | Avoids treating the workshop's illustrative price as the real bill. |
| Context composition: prompts, schemas, conversation, tool outputs, summaries | Shows what is actually consuming the available window. |
| Gross offloaded tokens and tokens subsequently read back | Makes the difference between initial truncation and net savings visible. |
| Full versus targeted retrieval counts, failures, and latency | Reveals when offloading creates excessive retrieval work. |
| Compaction input size, output size, latency, and cost | Helps judge whether a summary paid for itself. |
| Remaining context headroom and recent growth rate | Supports decisions before a request exceeds the usable window. |
| Source-inspection status for claims in the final answer | Helps detect confident synthesis based only on snippets. |

I would explicitly label exact provider-reported usage separately from character-based estimates. Without that distinction, a precise-looking savings counter can be misleading.

### 5. When would dynamic thresholds be better?

Dynamic thresholds would help in a mixed session that alternates between short questions, large research bursts, verbose build logs, and a final evidence-heavy synthesis. B already illustrates this unevenness: its cost turn adds 4,482 tokens, while several later turns add fewer than 800.

I would adapt policies to:

- The selected model's context window and reserved room for output and upcoming tool results.
- Recent token growth and likely remaining session length.
- Tool type and expected reuse: a large build log is different from a source passage needed for exact citations.
- Read-back frequency: repeated full reads suggest that the current offloading policy is counterproductive.
- Task phase: final synthesis may need stronger evidence retention than exploratory browsing.

For example, offload bulky logs sooner when headroom shrinks, but preserve critical source passages; compact older resolved discussion before a new research phase rather than automatically discarding evidence immediately before synthesis. A cooldown or hysteresis would prevent repeated compactions around one threshold.

The harness should expose policy changes and their reasons. Dynamic behavior that cannot be explained would make the experiment harder to debug, not easier.

### 6. How much do tool schemas matter?

Tool schemas are a recurring **per-request baseline**, not a block that necessarily accumulates once per turn inside a single prompt. If the schema set costs S input tokens and there are N model requests that include it, its uncached input contribution is approximately N times S. Actual billing may differ where cached-input pricing applies.

On a short session, schemas can represent a large fraction of a small prompt. On a long session, their fraction may shrink as history grows, but repeatedly sending them across many ReAct requests can still be meaningful. Offloading tool results and summarizing history do not eliminate that baseline.

The recordings do not report schema token counts, so the approximate tool count in the reflection prompt is not a measurement of schema cost here. I would measure serialized schema size with the model's tokenizer before optimizing it.

If that cost is material, I would consider concise descriptions, stable schemas that can benefit from provider caching, and task-scoped tool sets or tool discovery. Dynamic selection must preserve discoverability: hiding a needed `read()` or `recall()` tool could undermine the very retrieval workflow offloading relies on. Any reduction should be tested for routing quality and extra discovery calls, not judged by schema size alone.

## Conclusion and next experiment

This run pair supports a modest, specific conclusion: **offloading with selective retrieval can reduce the final context while preserving a broadly useful evaluation.** It does not show a 2-3x session-cost reduction, does not establish that all facts were retained, and does not test compaction.

For a stronger follow-up comparison:

1. Start both runs with the same AGENTS.md, prompts, model/deployment, and configuration except for the mechanisms being tested.
2. Record every model call's input/output usage and tool result size, not only the latest context display.
3. Use a fixed set of retrieved results, or otherwise control tool activity, to isolate memory effects from research variation.
4. Require the same rubric: source citations, provider-specific cost assumptions, labor assumptions, and an explicit alternatives list.
5. Run long enough to trigger compaction and check retention of deliberately selected facts afterward.
6. Score fact retention, successful retrieval, output quality, latency, and actual token cost separately.
