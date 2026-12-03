# Comparative Ranking Oracle — GenLayer Intelligent Contract

An Intelligent Contract that produces a **defensible total ranking of
3–8 text items** (grant proposals, hackathon submissions, candidates,
designs) by **pairwise comparative judgment aggregated statistically**.
Every item is compared against every other item on a stated criterion,
and the ranking is derived from the comparison matrix — never from an
absolute score assigned to an item in isolation.

## Live deployment (GenLayer Studio Next, chain 61997)

- **Contract:** `0x971624D82A2E5F048528868c8FE28379FaC04B67`
- **Deploy TX:** `0xcd6b1a27b9549d7a6c1c53428af63d6d6dc71d3af9b070786d51d8299d1d8823`
- **Explorer (contract):** https://explorer-studio-dev.genlayer.com/address/0x971624D82A2E5F048528868c8FE28379FaC04B67
- **Explorer (deploy tx):** https://explorer-studio-dev.genlayer.com/tx/0xcd6b1a27b9549d7a6c1c53428af63d6d6dc71d3af9b070786d51d8299d1d8823
- **RPC:** https://studio-next.genlayer.com/api
- **Deployer:** `0x898bc9eE1DD84Ab7E2319faAeC6cEDa864Ed2F00` (fresh testnet keypair, Studio faucet)
- **py-genlayer version (Depends):** `1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6`

Full on-chain proof (two ranking rounds read back from the chain) is in
[ONCHAIN_PROOF.md](ONCHAIN_PROOF.md). Ready-to-paste portal text is in
[SUBMISSION.md](SUBMISSION.md).

## The mechanism

`rank_round(round_id, criterion, items_json)` where `items_json` is a
JSON list of 3–8 `{"title", "text"}` items:

1. **Pairwise judgment.** The leader runs its OWN `exec_prompt` for
   every pair (i, j) — n·(n−1)/2 prompts — judging which item is
   stronger on the criterion and by what margin (1 = slight, 2 = clear,
   3 = decisive, or tie). The result is a pairwise win matrix.
2. **Deterministic statistical aggregation.**
   - **Copeland score** (wins − losses) is the primary ranking key.
   - **Bradley–Terry strengths** (100 fixed iterations, deterministic)
     break Copeland ties, then total win margin, then item index — so
     the output is always a total order, with per-item scores and the
     top margin recorded.
   - **Condorcet cycles are detected explicitly** (strongly connected
     components of the win graph). A cycle through the top item
     (A > B > C > A), or a top tie that Bradley–Terry and margins
     cannot separate, marks the round **contested** — with the reason
     and the contested group stored — instead of pretending a clean
     winner exists.
3. **Independent validator equivalence.** Every validator rebuilds the
   pairwise matrix with its OWN prompts, aggregates it with the same
   deterministic code, and accepts the leader only when:
   - the leader's aggregation is **exactly reproducible** from the
     leader's matrix (a leader cannot fake an order, a score, or a
     finalized status);
   - both orders share the **same top item**;
   - the **Kendall-tau distance** between the two orders is within the
     stated tolerance (`max(2, pairs/3)` — middle items may swap
     between honest validators, the winner may not);
   - both sides agree on **finalized vs contested** (and, if contested,
     on the reason and the contested group).
   Malformed validator output votes False. Disagreement rotates
   consensus to a new leader.

`get_round(round_id)` reads the stored ranking artifact back: items,
criterion, the canonical pairwise matrix with per-pair reasons, the
total order with ranked titles, per-item Copeland / Bradley–Terry /
win-margin scores, cycles, top margin, and the finalized/contested
status.

## Why this is not an evidence-screening contract

Evidence-screening contracts (claim + evidence → accept/reject/review
via a decision table, often with a quote/substring check) answer one
binary question about one submission. This contract does none of that:

| Evidence-screening | Comparative Ranking Oracle |
|---|---|
| One claim judged against its evidence | 3–8 items judged **against each other** |
| Absolute assessment labels (supported/contradicted/…) | Relative pairwise wins with margins |
| Deterministic decision table → verdict | Statistical aggregation (Copeland + Bradley–Terry) → total order |
| Quote/substring presence check | No quote check anywhere |
| Stored verdict (accept/reject/review) | Stored ranking artifact (matrix, scores, order, margins) |
| Disagreement = different verdict | Disagreement measured as Kendall-tau distance between orders |
| No notion of cycles | Condorcet cycles detected; top cycles make the round contested |

The reusable primitive here is **consensus ranking**: any process that
must order competing texts defensibly — grant rounds, hackathon
judging, candidate shortlists, design contests — can register a round
and get back an auditable order whose every pairwise step, score, and
disagreement bound is on-chain.

## Tests (39 passing, stdlib-only, no network)

The `genlayer` module is stubbed (`tests/genlayer_stub.py`) with
scripted per-pair LLM responses:

```bash
python -m unittest -v tests.test_ranking_oracle
# Ran 39 tests — OK
```

Coverage: Copeland scores and total order; Bradley–Terry monotonicity;
ties; three-way Copeland tie with a top cycle → contested; cycle below
the top still finalizes; top tie → contested, and a top tie separated
by Bradley–Terry finalizes; deterministic aggregation; matrix
validation; Kendall-tau distance and tolerance scaling; validator
equivalence (same order, middle swap within tolerance, different top,
beyond tolerance, finalized-vs-contested, contested group match/mismatch);
dishonest aggregation rejected **before any validator prompt runs**;
faked finalized status rejected; broken validator output disagrees;
end-to-end rounds (agreement stores, disagreement stores nothing,
contested round stored, leader/validator per-pair prompts identical,
3-item minimum, item-count bounds).

## Reproduce the deployment

```bash
cd scripts
npm install            # genlayer-js + viem
node build_deploy.mjs ../contracts/ranking_contract.py <SENDER> | awk '/---TX---/{f=1;next} f' > /tmp/tx.json
python3 sign_broadcast.py /tmp/tx.json
# Run a ranking round:
node build_call.mjs <SENDER> <CONTRACT> rank_round '["R-001","<criterion>","<items-json>"]' | awk '/---TX---/{f=1;next} f' > /tmp/tx.json
python3 sign_broadcast.py /tmp/tx.json
# Read back:
node verify.mjs <CONTRACT> R-001
```

Documented gotchas (handled by these scripts): the GenLayer node
rejects 2-param `eth_estimateGas` (use 1-param); gas price 0, legacy tx
with no `type` field; transactions go to the consensus contract via
`addTransaction`; the deployed address is read from the deploy tx's
`to_address` (the EVM receipt has no `contractAddress`).

## Layout

```
contracts/ranking_contract.py   the intelligent contract
tests/                          stub-based local tests (39 passing)
scripts/                        deploy / call / sign+broadcast / verify
ONCHAIN_PROOF.md                live tx hashes + read-back results
SUBMISSION.md                   ready-to-paste portal submission text
```
