# The client names the crosswalk

When the source and target schema of a request differ, the client sends `crosswalk_id`, even if only one
crosswalk connects the two schemas. MTS never picks a crosswalk by itself. A request without it fails
with `400 invalid_request`. A request within one schema (a converter or only validation) needs no
`crosswalk_id`.

Each schema pair still has one *default crosswalk* (`is_default` in the catalog; automatic when the
pair has one crosswalk). Only the web interface uses it, to preselect a crosswalk.

We chose this because results should be reproducible and adding a crosswalk should never break a
client. Before, MTS ran the only crosswalk of a pair when `crosswalk_id` was left out, and answered
`ambiguous_crosswalk` once a pair had two. So adding a second crosswalk broke every client that left
it out. The price is one more field in every cross-schema request, and a breaking change now. It was
made in December 2026, when MTS had no real API clients yet.

## Considered options

- **Optional `crosswalk_id`, required only when a pair has several** (the earlier behaviour): simplest
  for clients, no change needed. Not chosen: every second crosswalk for a pair breaks clients of that
  pair.
- **Optional, and the default crosswalk runs when it's left out**: nothing breaks when a crosswalk is
  added. Not chosen: when an operator moves the default, clients silently get different output.
- **Optional, and the first crosswalk in the catalog runs**: no marking needed. Not chosen: the result
  depends on the order of entries in `catalog.json`.

## Consequences

- Every example, tutorial and test that crosses schemas sends `crosswalk_id`; the web form always sends
  the chosen one.
- `ambiguous_crosswalk` no longer exists: a request names one crosswalk or fails.
- `is_default` on crosswalks only affects the web interface. Changing it doesn't change what API clients
  get.
