# Architecture

## System boundaries

- `frontend`: React product experience and API integration.
- `backend`: FastAPI REST API, authorization, persistence, and domain workflows.
- `ml_engine`: classification, embeddings, ranking, and evaluation.
- `cli`: authenticated command-line workflows.
- `infrastructure`: deployment and container configuration.

## Phase 1 constraints

The initial slice establishes buildability and system boundaries. It does not claim that authentication, database-backed sessions, ML, or container reproduction are implemented.

