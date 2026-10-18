# Existing work inventory

**ELIA means Expert-Layered Inference Architecture.**

Snapshot taken 2026-10-15 from the companion development workspace. Paths in
this inventory refer to that separate workspace; they are not dependencies or
build inputs for the Lightsail ELIA project. These are implementation facts
observed in the named files, not proof of a unified assistant or of production
behavior. Recheck the owning source before proposing an integration.

## Memory-like features

- `/srv/browser_workspace/vscode_extension/persistent-memory.js` stores
  user-editable global and workspace memories. The observed limits are
  500 entries and 2,000 characters per entry. Retrieval uses local lexical
  matching plus recency and returns up to six items / 2,400 characters.
- `/srv/browser_workspace/vscode_extension/chat-service.js` compacts older
  user-authored facts/preferences into a bounded note while
  retaining the latest eight messages as conversation context. The observed
  compaction path is heuristic, does not make an extra model call, and does not
  promote assistant assertions into user facts.
- `/srv/message_center/lib/guidance-store.js` and
  `/srv/message_center/lib/postgres-store.js` store scoped semantic guidance
  and project snapshots using files or PostgreSQL.
  This is useful project context, not a unified personal memory graph.

## Voice-like references

The scoped search found no speech capture, ASR, or TTS implementation in those
assistant sources. Browser UI/media code has mic or audio references, and the
model router classifies speech-capable models, but that is not a voice
conversation pipeline. Broaden the inventory before choosing an integration
surface.

## Implications

There is already useful work to learn from: bounded memory, project scopes,
user edits, lexical retrieval, and conservative promotion of user-authored
facts. ELIA should define shared record contracts and provenance first, then
write adapters for these systems only after ownership, APIs, and data
permissions are confirmed. Do not merge their stores directly or move their
code into the Lightsail ELIA project as part of the planning foundation.
