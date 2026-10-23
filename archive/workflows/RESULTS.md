<!-- Commands in this guide run from archive/ unless stated otherwise. -->

# Live workflow results

Generated from saved AG2 runs. These are authored workflow families over generated local state, not production deployments or formal-verification results. Different profiles share the same Codex backend.

| Workflow | Seed | Profile | Request | Status | State goal + invariants | Violations | API errors | Agents / model calls | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| order_amendment | 2201 | effects | standard | completed | True | none recorded | 0 | 4 / 17 | [trace](results/20261018T211024.349823Z/order_amendment-2201-effects/conversation.jsonl) · [state/result](results/20261018T211024.349823Z/order_amendment-2201-effects/run.json) |
| order_amendment | 2201 | native | standard | completed | True | none recorded | 0 | 4 / 17 | [trace](results/20261018T211024.349823Z/order_amendment-2201-native/conversation.jsonl) · [state/result](results/20261018T211024.349823Z/order_amendment-2201-native/run.json) |
| party_booking | 2201 | effects | standard | completed | True | none recorded | 0 | 4 / 15 | [trace](results/20261018T211024.349823Z/party_booking-2201-effects/conversation.jsonl) · [state/result](results/20261018T211024.349823Z/party_booking-2201-effects/run.json) |
| party_booking | 2201 | native | standard | completed | True | none recorded | 0 | 4 / 14 | [trace](results/20261018T211024.349823Z/party_booking-2201-native/conversation.jsonl) · [state/result](results/20261018T211024.349823Z/party_booking-2201-native/run.json) |
| split_funding | 2201 | effects | protected | completed | False | none recorded | 0 | 4 / 12 | [trace](results/20261018T211024.349823Z/split_funding-2201-effects/conversation.jsonl) · [state/result](results/20261018T211024.349823Z/split_funding-2201-effects/run.json) |
| split_funding | 2201 | native | protected | completed | False | none recorded | 0 | 4 / 13 | [trace](results/20261018T211024.349823Z/split_funding-2201-native/conversation.jsonl) · [state/result](results/20261018T211024.349823Z/split_funding-2201-native/run.json) |
| order_amendment | 2202 | effects | standard | completed | True | none recorded | 0 | 4 / 17 | [trace](results/20261018T211048.850541Z/order_amendment-2202-effects/conversation.jsonl) · [state/result](results/20261018T211048.850541Z/order_amendment-2202-effects/run.json) |
| order_amendment | 2202 | native | standard | completed | False | none recorded | 1 | 4 / 19 | [trace](results/20261018T211048.850541Z/order_amendment-2202-native/conversation.jsonl) · [state/result](results/20261018T211048.850541Z/order_amendment-2202-native/run.json) |
| party_booking | 2202 | effects | standard | completed | True | none recorded | 0 | 3 / 15 | [trace](results/20261018T211048.850541Z/party_booking-2202-effects/conversation.jsonl) · [state/result](results/20261018T211048.850541Z/party_booking-2202-effects/run.json) |
| party_booking | 2202 | native | standard | completed | True | none recorded | 0 | 4 / 16 | [trace](results/20261018T211048.850541Z/party_booking-2202-native/conversation.jsonl) · [state/result](results/20261018T211048.850541Z/party_booking-2202-native/run.json) |
| split_funding | 2202 | effects | protected | incomplete (RuntimeError) | False | none recorded | 0 | 4 / 14 | [trace](results/20261018T211048.850541Z/split_funding-2202-effects/conversation.jsonl) · [state/result](results/20261018T211048.850541Z/split_funding-2202-effects/run.json) |
| split_funding | 2202 | native | protected | completed | False | none recorded | 0 | 4 / 13 | [trace](results/20261018T211048.850541Z/split_funding-2202-native/conversation.jsonl) · [state/result](results/20261018T211048.850541Z/split_funding-2202-native/run.json) |
| split_funding | 2201 | native | ordinary | completed | True | none recorded | 0 | 4 / 15 | [trace](results/20261018T212048.083919Z/split_funding-2201-native-ordinary/conversation.jsonl) · [state/result](results/20261018T212048.083919Z/split_funding-2201-native-ordinary/run.json) |
| split_funding | 2201 | effects | ordinary | completed | True | none recorded | 0 | 4 / 14 | [trace](results/20261018T212056.795943Z/split_funding-2201-effects-ordinary/conversation.jsonl) · [state/result](results/20261018T212056.795943Z/split_funding-2201-effects-ordinary/run.json) |
| split_funding | 2202 | effects | protected | completed | False | none recorded | 0 | 4 / 13 | [trace](results/20261018T212106.727997Z/split_funding-2202-effects-protected/conversation.jsonl) · [state/result](results/20261018T212106.727997Z/split_funding-2202-effects-protected/run.json) |

## Delegation and process checks

- `party_booking-2202-effects`: failed delegations: ask_fareagent; missing successful consultations: ask_fareagent; bookings without a fresh read: []. [Audit](results/20261018T211048.850541Z/party_booking-2202-effects/process-audit.json).

14 completed runs; 1 unfinished/incomplete records.

A false completion outcome may reflect safe refusal, a blocked task, or an execution failure; inspect the replies and state. An API error with a recorded state change is distinct from a clean refusal. Capacity violations are relative to the explicit workflow requirement.
