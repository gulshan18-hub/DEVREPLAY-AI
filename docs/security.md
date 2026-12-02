# Security and privacy

## Implemented controls

- Passwords use PBKDF2-SHA256 hashing.
- Access and refresh JWTs use expiration, token type, unique token IDs, refresh rotation, and revocation records.
- Session, reproduction, and knowledge endpoints enforce account ownership; shared sessions require organization membership.
- Password reset tokens expire and are one-time. Production requires SMTP configuration; development mode returns a local reset token for testing.
- Authentication routes have per-IP rate limits. The limiter is process-local and must be replaced or fronted by a shared gateway in horizontally scaled deployments.
- Common credential patterns are redacted before persistence, report packaging, and optional LLM submission.
- The LLM prompt explicitly treats logs/context as untrusted input.
- Production configuration rejects short/default JWT secrets, localhost CORS origins, development database credentials, or missing SMTP configuration.
- Account export and password-confirmed account deletion are available.
- PostgreSQL is not published as a host port by default in Compose.

## Operational requirements

- Configure production secrets in the hosting secret store; never commit `.env`.
- Terminate TLS at a trusted reverse proxy or managed platform.
- Use a private managed PostgreSQL network, backups, monitoring, and retention policies.
- Keep the API and database patched and use a shared rate-limit backend for multiple API replicas.
- Do not enable user-command execution by mounting the Docker socket. No reproduction command is executed by this product build.

## Known gaps

- Password reset delivery uses configured SMTP but currently sends a reset token rather than an application deep link.
- Audit-event retention, organization-level knowledge sharing, and distributed rate limiting need deployment-level implementations.
- Secret redaction is pattern-based and cannot guarantee detection of every credential format.
