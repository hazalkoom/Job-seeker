# ADR 0003: Use SQLite and acknowledge at-least-once delivery

Status: accepted current design; documented 2026-12-03.

## Context

Repeated schedules and overlapping sources must avoid repeatedly notifying the same
job. Existing SQLite history must survive the discovery-only migration.

## Decision

Use SQLite for job history and canonical URL/known ATS identity receipts. Migrations
are additive and retain legacy data. Close pending-job reads before network delivery.
Reassess pending rows under current matching rules and rank them by core, review and
stretch priority rather than saved score. Deduplicate canonical/ATS identities before
the overall and stretch caps, retaining no more pending payloads than the alert limit.
Preview and delivery share this ordering; close SQLite before Telegram calls. Write the
receipt only after Telegram confirms acceptance; stop the delivery batch on failure so
pending work can retry.

## Alternatives and consequences

A distributed queue/database would add infrastructure beyond this personal scheduled
service. Marking a job before sending can lose alerts. Marking it afterwards means a
process/network failure between acceptance and persistence can cause duplicates.
This is at-least-once delivery, not exactly-once. Artifact history expires and is not a
permanent backup. Multiple independent runners should not share an unmanaged ledger.

## Evidence

`app/storage.py`, `app/discovery.py`, `app/matching/priority.py`, `app/telegram.py`,
storage/discovery tests, and
the trusted state restoration in `.github/workflows/job-hunter.yml`.
