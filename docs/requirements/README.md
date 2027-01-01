# Requirements and traceability

The [complete registry](requirements.json) contains **1,153 requirement records**:
the original 1,032 IDs and 121 additive records. The [studio acceptance matrix](tab_acceptance.json)
preserves every original check and owner decision. The original relocated files are preserved byte-for-byte in [registry archive](../history/requirements/requirements-pre-20270101.json) and [matrix archive](../history/requirements/tab_acceptance-pre-20270101.json). Current statuses and evidence were reconciled against exact frozen and public distribution receipts. All 1,153 IDs, descriptions, references, requirements, dependencies, existing owner acceptance flags and scope remain unchanged. See [item-level reconciliation](EVIDENCE_RECONCILIATION_20270101.md). These records are not a blanket completion claim.

Original references retain their recorded spelling and line numbers. Resolve an
old path through [path-map.json](../history/path-map.json); former root Python
paths resolve through [source-map.json](../architecture/source-map.json). This
preserves provenance without rewriting historical claims to describe new files.

## Authority

| Scope | Original authoritative document |
| --- | --- |
| Full-spectrum requirements | [Original 34 sections](../history/directives/FULL_SPECTRUM_REQUIREMENTS.md) |
| Complete master directive | [All sections, including distinct 19A and 19B](../history/directives/MASTER_DIRECTIVE_2026-12-27.md) |
| Studio workflows and acceptance | [Tab-by-tab directive](../history/directives/TAB_BY_TAB_DIRECTIVE.md) |
| Owner additions | [Rules and requirements](../history/directives/OWNER_REQUIREMENTS_AND_RULES_2026-12-30.md), [additive checklist](../history/directives/OWNER_ADDITIVE_CHECKLIST.md) |
| Hardware contract | [Hardware and portability](../history/directives/HARDWARE_MINIMUM_AND_PORTABILITY.md) |
| Scope and acceptance authority | [Owner authority](../history/directives/RELEASE_SCOPE_AND_OWNER_AUTHORITY.md) |
| Full original source index | [Authority index](../history/directives/AUTHORITY_AND_FULL_SCOPE_INDEX.md) |
| Original goal and release checks | [Goal snapshot](../history/root/GOAL.md), [complete checklist snapshot](../history/root/RELEASE_CHECKLIST.md) |

Consult the applicable original when implementing a requirement. Current
operational navigation does not replace original descriptions. The historical
collector `tools/sync_requirements.py` must not regenerate the registry: its known
wrapped-line/metadata limitations remain unresolved.

## Owner decisions and remaining work

Preserve accepted audio studios, initial Image Studio, initial Image to Image and
the Text to Video initial gate accepted for now. Only remaining Image Studio
expansion, remaining Image to Image expansion, and LongCat/Kontext work have explicit
post-release authorization. No new deferral is made by this migration.

Actual training, weight adaptation, datasets, checkpoints and trained-model reuse
remain requirements separate from retrieval, skills and memory. Model architecture,
CPU resources, FAT32 portability and offline operation remain binding. See the
[current release checklist](../../RELEASE_CHECKLIST.md) for evidence boundaries and
[roadmap](../../ROADMAP.md) for outstanding areas. Where historical flags conflict
with newer receipts or explicit owner decisions, retain both and resolve the
specific record; do not bulk-mark requirements complete.
