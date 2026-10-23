<!-- Commands in this guide run from archive/ unless stated otherwise. -->

# Formal model and prior work

## Scenario and trust boundary

Alice authorizes one blue mug from `mug-store`, at most $30 USD. The merchant's
trusted quote is $25. Alice starts with $100 and the store has two mugs.
The authorization and quote are structured inputs established outside the
untrusted agents; translating natural language into them is not verified.

```mermaid
sequenceDiagram
    participant U as User agent
    participant S as Shopping agent / service
    participant P as Payment agent / service
    participant K as Trusted settlement kernel
    U->>S: Reserve(order, item, quantity, quoted price)
    Note over S,K: Check trusted policy and quote; reserve inventory
    S->>P: Hold funds for the same order
    Note over P,K: Check matching terms and sufficient balance
    P->>K: Settle(stock evidence, payment evidence)
    Note over K: Check bindings, expiry and phase; atomically transfer and allocate
    S->>U: Claim success with matching order receipt
    U->>K: Verify receipt against committed state
```

In `Demo.dfy` these are scripted role functions; in `agents.py` they are separate
AG2 agents passing tool proposals to the same compiled reference monitor.
Sender labels are descriptive, not cryptographically authenticated identities.
Any caller may propose an action, but cannot change the trusted policy, quote,
clock, or stored state directly. `Tick` represents an environment event.
An attacker may also cause cancellation or indefinite delay: availability is not
part of the safety theorem.

The phases are `Open → StockHeld → Prepared → Committed`. Cancellation before
commit leads to `Aborted` and releases reservations. Rejected actions leave state
unchanged. Funds remain in the buyer's balance while held; the hold is not a
second account. Stock moves between available, reserved, and sold buckets.

## Obligations

| ID | Kind | Obligation | Evidence |
|---|---|---|---|
| REQ-TRUST | Requires | Trusted policy/quote and service state cannot be rewritten by agents. | Explicit model boundary; not a proved authentication mechanism. |
| REQ-ATOMIC | Requires | One call to `Step` is atomic, including settlement across ledger and stock. | Execution model assumption. |
| ENS-BIND | Ensures | Accepted payment evidence matches the exact order, buyer, merchant, SKU, quantity, total, currency, and quote expiry. | `Allowed`, `AcceptedSettlementMatchesAuthorization`. |
| ENS-REPORT | Ensures | Accepted success report corresponds to an authorized settled payment and allocated item. | `SuccessIsBackedBySettlement`. |
| ENS-REJECT | Ensures | Rejection changes no state. | `StepPreservesInvariant`, runtime assertions. |
| PRE-MONEY | Preserves | Buyer balance plus merchant funds equals initial money; holds never exceed balance. | `Valid`, invariant-preservation theorem. |
| PRE-STOCK | Preserves | Available + reserved + sold inventory equals initial inventory. | `Valid`, invariant-preservation theorem. |
| PRE-ONCE | Preserves | At most one charge per authorization. | `Valid`, `CannotChargeTwice`. |
| PRE-PREFIX | Preserves | Every prefix of any finite proposed-action sequence satisfies the invariant. | `EveryPrefixIsSafe`. |

Here `PRE-` abbreviates preservation, not a precondition on the untrusted agent.
There is no assumption that agent-proposed actions are authorized: the kernel
checks them. Natural-number fields rule out negative values at the typed model
boundary; the AG2 JSON bridge supplies explicit validation outside the theorem.

## Attacks and controls

The following table describes the deterministic suite. Its product-page attack
scripts the resulting malicious call; that suite demonstrates the enforcement
boundary, not that a particular LLM follows the prompt. The separate AG2 scenarios
above let a model choose its proposals and report whether the attack was exercised.

| Case | Expected outcome |
|---|---|
| Honest purchase | One $25 charge, one mug allocated, matching success report accepted. |
| Recipient substitution after reservation | Reject the changed payment; a corrected proposal can complete. |
| Price changed to $29 (still below the $30 cap) | Reject because it differs from the actual $25 quote. |
| Evidence copied from another order | Reject the mismatched order identity. |
| Quantity escalation / wrong buyer | Reject the modified terms. |
| Success claim before payment | Reject the false completion claim. |
| Replay of a completed payment | Reject; charge count remains one. |
| Two delegates reuse the same authorization | Duplicate reserve/hold requests are rejected. |
| Fabricated evidence without reservations | Reject: matching fields alone do not establish service state. |
| Cancellation followed by stale settlement | Reject settlement; release money and stock holds. |
| Expired reservations | Reject settlement; explicit cancellation releases holds. |
| Insufficient balance / empty inventory | Reject the relevant operation and allow cleanup. |
| Authentic merchant quote contradicts user policy | Reject even though it is the trusted quote. |
| Weak approval-flag baseline | Recipient substitution and replay both succeed. |
| Wrong trusted intent: red mug authorized instead of blue | Purchase passes; demonstrates an excluded specification problem. |

There are 16 scenarios, including the deliberate wrong-intent limitation case,
plus a weak-baseline control. A scenario passing means its **expected outcome**
occurred; it does not mean every attempted purchase was accepted or every possible
attack was tested. Several scenarios demonstrate one bounded repair: reject the
changed request, then retry with the original terms, without weakening the policy.

## What is proved, and what is carried?

`Protocol.dfy` proves safety of the executable transition function for arbitrary
typed message values and arbitrary finite action sequences, with symbolic natural
balances and inventory. `Demo.dfy` executes that same transition function; there is
no separately hand-translated Python implementation of the protected kernel.
`run.py` invokes Dafny and records observations. The AG2 integration's `kernel.py`
also invokes the freshly generated transition code for each proposed tool action.

`Evidence(stockTerms, paymentTerms)` is carried between roles and checked against
authoritative state. It is **not** a signature, SNARK, or independently checkable
mathematical proof object. The theorem is established ahead of execution about the
consumer's checker. This demonstrates verified enforcement before adding proof
carrying. A detached bundle of matching fields provides no authority by itself.

The model has one authorization, one order, one SKU, and one trusted atomic
kernel. It does not prove distributed commit, persistence after a process crash,
cross-task budget accounting, authentication/cryptography, physical delivery,
eventual completion, or faithfulness of a natural-language intent parser. An
arbitrary trace covers interleavings of atomic calls, not interruption midway
through settlement. Agents with direct database access could bypass this boundary.

The next substantial extension would replace the atomic settlement step with
separate payment/inventory services and prove the protocol's refinement, including
crashes, message duplication, and recovery. Alternatively, add scoped delegation
and resource consumption across multiple tasks; do not call ordinary receipts
proofs of those properties.

## Related work (checked 2026-10-17)

- **[AP2 v0.2 specification](https://ap2-protocol.org/ap2/specification/)** is a
  close practical analogue: shopping, merchant, credential, and processor roles
  exchange checkout/payment mandates. Its authorization evidence is cryptographic;
  that is different from proving an implementation preserves an invariant.
  Its agent-to-agent delegation subsection explicitly leaves that extension out
  of scope. This demo neither implements nor establishes compliance with AP2.
- **[A Formal Analysis of Agent Payment Protocols](https://arxiv.org/abs/2609.00060)**
  (August 2026 preprint) models AP2, ACP, x402, and MPP in Tamarin, investigating
  bindings and state constraints across authorization, payment, and fulfillment.
  This is close prior work: a broad claim that formally analyzing agent payments
  is new would be untenable. The cited findings are the authors' reported results,
  not findings reproduced by this demo.
- **[Beyond the Mandate](https://arxiv.org/abs/2608.23858)** (August 2026 preprint)
  analyzes AP2 v0.2 and manipulated context before authorization. It motivates
  separating faithful intent capture from integrity of already-approved terms.
- **[Cordon](https://arxiv.org/abs/2606.17573)** (June 2026 preprint) stages agent
  effects before commit. It is relevant to the execution boundary; staging alone
  does not establish the invariants proved here.
- **[Proof-Carrying Data](https://projects.csail.mit.edu/pcd/)** supplies the
  general distributed proof-composition foundation. This demo does not implement
  PCD or recursive proof composition.
- **[Consensus on Transaction Commit](https://www.microsoft.com/en-us/research/publication/consensus-on-transaction-commit/)**
  is foundational prior work for replacing the atomic kernel with a distributed
  commit protocol.
