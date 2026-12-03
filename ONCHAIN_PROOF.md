# On-chain proof — Comparative Ranking Oracle

Network: GenLayer Studio Next testnet, chain 61997.
RPC: https://studio-next.genlayer.com/api
Deployer: `0x898bc9eE1DD84Ab7E2319faAeC6cEDa864Ed2F00` (fresh testnet
keypair funded from the Studio faucet; no user wallet involved).

## Contract

- **Address:** `0x971624D82A2E5F048528868c8FE28379FaC04B67`
- **Explorer:** https://explorer-studio-dev.genlayer.com/address/0x971624D82A2E5F048528868c8FE28379FaC04B67
- **Deploy TX:** `0xcd6b1a27b9549d7a6c1c53428af63d6d6dc71d3af9b070786d51d8299d1d8823`
  (FINALIZED, MAJORITY_AGREE — 3 agree / 2 idle)
- **Explorer (deploy tx):** https://explorer-studio-dev.genlayer.com/tx/0xcd6b1a27b9549d7a6c1c53428af63d6d6dc71d3af9b070786d51d8299d1d8823
- On-chain code verified **byte-identical** to
  `contracts/ranking_contract.py` (22,651 bytes) via
  `gen_getContractCode`.

## Round 1 — GRANT-2026-001 (4 grant proposals)

- **TX:** `0x492b66229322fcdbf889ce951d492ed48ccf2976ac994725ca923ca3ed3a04ba`
  (FINALIZED, MAJORITY_AGREE — 3 agree / 2 idle)
- **Explorer:** https://explorer-studio-dev.genlayer.com/tx/0x492b66229322fcdbf889ce951d492ed48ccf2976ac994725ca923ca3ed3a04ba
- Criterion: "expected impact per dollar over 12 months"
- Items: Rural Water Sensors Network; Youth Coding Bootcamp;
  Community Mural Program; AI Chatbot for Everything
- **Read back via `get_round("GRANT-2026-001")`: status `finalized`**,
  contested_reason `none`, top_margin 2, cycles []
- Final order: Rural Water Sensors Network > Youth Coding Bootcamp >
  Community Mural Program > AI Chatbot for Everything
- Scores (Copeland / Bradley–Terry micro-units / win margin / W-L-T):
  - Rural Water Sensors Network: 3 / 5,717,251 / +9 / 3-0-0
  - Youth Coding Bootcamp: 1 / 1,683,381 / +3 / 2-1-0
  - Community Mural Program: −1 / 593,805 / −3 / 1-2-0
  - AI Chatbot for Everything: −3 / 174,817 / −9 / 0-3-0
- All 6 pairwise judgments decisive at margin 3, each with a stored
  one-sentence reason (e.g. Water > Bootcamp: "Item A achieves vastly
  greater scale by impacting 60,000 residents for $48,000…").

## Round 2 — HACK-2026-001 (5 hackathon projects)

- **TX:** `0xc59ef1355e1ae91a73a17841780872b5ea471f47e225ae4b6726934206bb6381`
  (FINALIZED, MAJORITY_AGREE — 3 agree / 2 idle)
- **Explorer:** https://explorer-studio-dev.genlayer.com/tx/0xc59ef1355e1ae91a73a17841780872b5ea471f47e225ae4b6726934206bb6381
- Criterion: "technical novelty and working demo quality"
- Items: Verifiable Credential Wallet; DAO Treasury Risk Dashboard;
  NFT Ticketing Platform; Decentralized Weather Oracle; Token Price
  Predictor Bot
- **Read back via `get_round("HACK-2026-001")`: status `finalized`**,
  contested_reason `none`, top_margin 2, tau_tolerance 3, cycles []
- Final order: Verifiable Credential Wallet > DAO Treasury Risk
  Dashboard > NFT Ticketing Platform > Decentralized Weather Oracle >
  Token Price Predictor Bot
- Scores (Copeland / Bradley–Terry micro-units / win margin / W-L-T):
  - Verifiable Credential Wallet: 4 / 8,481,766 / +10 / 4-0-0
  - DAO Treasury Risk Dashboard: 2 / 2,574,749 / +4 / 3-1-0
  - NFT Ticketing Platform: 0 / 998,184 / +2 / 2-2-0
  - Decentralized Weather Oracle: −2 / 386,862 / −5 / 1-3-0
  - Token Price Predictor Bot: −4 / 117,283 / −11 / 0-4-0
- All 10 pairwise judgments stored with margins 1–3 and reasons; the
  closest pair (Risk Dashboard > NFT Ticketing) was judged margin 1
  ("edging…"), showing the margin scale discriminates instead of
  saturating.

## Engineering note (float → integer micro-units)

A first deployment (`0x3bb92Ff290883C0064bf4CA36042E7Bdc86Ab049`) stored
Bradley–Terry strengths as Python floats; its first ranking round
failed with leader `exit_code 1` because GenLayer calldata has no
float type. The contract was fixed to carry strengths as integer
micro-units (strength × 1,000,000) everywhere — no float appears in
any returned or stored structure — redeployed at the address above,
and both rounds above ran on the fixed code. The superseded deployment
is not used.

## Reproduce the read-backs

```bash
cd scripts
node verify.mjs 0x971624D82A2E5F048528868c8FE28379FaC04B67 GRANT-2026-001
node verify.mjs 0x971624D82A2E5F048528868c8FE28379FaC04B67 HACK-2026-001
```
