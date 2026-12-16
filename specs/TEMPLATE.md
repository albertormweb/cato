---
size: S | M | L
status: DRAFT
---

# NNNN — <title>

## Problem

What is wrong or missing today, and how you know.

## Goal

What must be true when this is done.

## Scope

In: ...
Out: ...

## Premises

Filled by the writer before code (M and L).

| Claim (spec or docs) | What the code shows (`path:line`) | confirmed / false / nuanced |
|---|---|---|

## Open decisions

Filled by the writer before code (M and L). Each with options and the
writer's lean.

## Acceptance checks

At least one end-to-end check, written before the implementation and failing
before it. Name the test or script and what it observes.

## Acceptance gate

The auditor's acceptance-mode verdict on the checks above (PASS / FAIL, report
path), before the spec goes to the human.
