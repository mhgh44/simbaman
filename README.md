# SimbaMan

Persian RTL team and task management application with Python/PostgreSQL backend, responsive browser UI, PWA support, and local messaging integration. External AI/MCP routes are disabled in this release.

This repository contains a source-only snapshot. Live databases, user data, deployment-specific configuration, invite hashes, credentials, backups and private keys are intentionally excluded. Public integration endpoints in the source are illustrative; replace the example.invalid host with your own deployment settings before use. Proprietary or unverified Pinar font assets are not included; separately licensed fonts retain their notices.

The code uses Python (psycopg), JavaScript and optional Node.js web-push. This is a source review snapshot, not an unattended production installer. Do not copy production data into this repository.

## UI review snapshot

This public snapshot includes the current Persian RTL web UI, local quick-task parsing, offline Vosk speech worker source, reusable UI components and the command/approval flow. Production addresses and connection identifiers are replaced with example placeholders. Databases, configuration, tokens, private keys, model weights, user recordings and deployment credentials are not included. The ASR worker requires Vosk, FFmpeg and a separately installed Persian model. The source is intended for code and UI review, not deployment with production credentials.

## Release 62-arc1-local1

Includes the relational ARC source and schema migration scripts (no database dumps), offline command handling and local speech processing. External AI routes are disabled. The offline language model has not yet been integrated into the production assistant.
