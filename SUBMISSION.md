# Portal submission text — Comparative Ranking Oracle (Intelligent Contract)

Copy the sections below into the GenLayer Builder portal
(Intelligent Contracts contribution). Replace `<REPO-URL>` with the public
GitHub URL of this repo once pushed.

## Title

Comparative Ranking Oracle — consensus total ranking of competing texts by pairwise judgment and statistical aggregation

## Description

A reusable Intelligent Contract that ranks 3–8 competing texts (grants, hackathon submissions, candidates) by pairwise judgment aggregated statistically — distinct from evidence-screening: no claim to verify, no decision table, no quote check. The leader runs its own exec_prompt for every pair on a stated criterion (winner + margin 1–3 or tie), producing a win matrix. Aggregation is deterministic: Copeland score (wins − losses) primary, Bradley–Terry strengths and win margin as tie-breaks, yielding a total order with per-item scores. Condorcet cycles are detected; a cycle through the top item or an inseparable top tie marks the round contested, with reason and group stored. Each validator independently rebuilds the matrix, accepting only if the leader's aggregation is exactly reproducible from its matrix, both orders share the same top item, Kendall-tau distance is within tolerance, and finalized/contested status agrees. Live on Studio Next with two finalized rounds; 39 tests pass.

## What it judges

Which of 3–8 submitted texts is strongest on a caller-stated criterion, expressed as a defensible total order: every pairwise win, margin, Copeland and Bradley–Terry score, cycle, and the finalized/contested status are stored on-chain via `get_round(round_id)`.

## Evidence links

- Repository: <REPO-URL>
- Contract source: <REPO-URL>/blob/main/contracts/ranking_contract.py
- Live contract (Studio Next, chain 61997): 0x971624D82A2E5F048528868c8FE28379FaC04B67
- Explorer (contract): https://explorer-studio-dev.genlayer.com/address/0x971624D82A2E5F048528868c8FE28379FaC04B67
- Deploy TX: https://explorer-studio-dev.genlayer.com/tx/0xcd6b1a27b9549d7a6c1c53428af63d6d6dc71d3af9b070786d51d8299d1d8823
- Round 1 TX (GRANT-2026-001, 4 grant proposals → finalized ranking): https://explorer-studio-dev.genlayer.com/tx/0x492b66229322fcdbf889ce951d492ed48ccf2976ac994725ca923ca3ed3a04ba
- Round 2 TX (HACK-2026-001, 5 hackathon projects → finalized ranking): https://explorer-studio-dev.genlayer.com/tx/0xc59ef1355e1ae91a73a17841780872b5ea471f47e225ae4b6726934206bb6381
- On-chain proof doc: <REPO-URL>/blob/main/ONCHAIN_PROOF.md
- Tests: 39/39 passing locally (stdlib unittest, stubbed genlayer module) — `python -m unittest -v tests.test_ranking_oracle`
