# Katana Memory Sync Protocol v1

## Goal
Keep one logical memory identity across Supabase, Notion, and Google Drive without treating cross-platform replicas as accidental duplicates.

## Source of truth
- Supabase is the canonical metadata and synchronization control plane.
- Notion and Google Drive are replicas/read surfaces, not competing sources of truth.
- GitHub stores versioned implementation and protocol documentation.
- Katana workers perform synchronization; credentials stay in the deployment secret manager.

## Identity and versioning
Every logical memory has one stable `memory_id` (UUID). Each content change increments `version`. A SHA-256 `content_hash` identifies the exact exported representation. A replica is current only when its `synced_version` and `content_hash` match the canonical version/hash.

## Replica semantics
A copy in Notion and a copy in Drive are expected replicas, not duplicates to delete. Duplicate detection is scoped to one platform and must never auto-delete. Conflicts are recorded and quarantined for review; last-write-wins is not permitted.

## Access levels
- `public`: approved for broad agent access.
- `project`: limited to agents assigned to that project.
- `private`: excluded from external replicas by default.
- `sensitive`: excluded from all automatic replication.

Default is deny. A target receives only records whose access level is explicitly allowed.

## Sync lifecycle
1. Canonical record changes in Supabase.
2. Worker creates a sync job with memory_id, version, target, and content hash.
3. Worker exports only approved content to the target.
4. Worker verifies the remote object and records its external ID, URL, hash, version, and sync time.
5. Failed jobs retry with bounded backoff; repeated failures become `blocked` and are visible in the run log.

## Safety rules
- Never put secrets, credentials, or private/sensitive records into Notion or Drive exports.
- Never overwrite a newer remote version.
- Never auto-delete cross-platform replicas.
- Never create permissive RLS policies merely to make synchronization work.
- Worker credentials are server-side only; never ship Supabase service-role keys to clients.
- Audit every sync attempt and retain error details without copying private content into logs.

## Initial implementation boundary
The first database migration creates internal synchronization metadata tables in a non-API schema. It does not alter existing `public.memories`, `public.notes`, or `public.requests` rows. It does not create external pages/files or enable automatic synchronization. Those adapters are separate implementation steps.
