# necsora-deployer

The *composer* described in `necsora-conventions` (docs/04-composition.md): it reads an
`application.yaml`, validates it, and generates the deployment files.

> Status: v0, local development only.

## Usage

```bash
pip install -e .            # needs necsora-conventions
necsora-deploy application.yaml --components ./components -o deploy
IDENTITY_SIGNING_KEY=... docker compose -f deploy/docker-compose.yaml up
```

- `--components`: folder with `<name>/component.yaml` for the components taken from the catalog.
  Components with a local `source:` are read from that folder (built from its `Dockerfile` if it has one).
- The application is checked with `check_application` first; nothing is written if it is invalid.

## What v0 generates

| Output | Contents |
|---|---|
| `docker-compose.yaml` | One service per component, one local container per resource (`postgres`, `broker` → NATS, `smtp` → Mailpit, `redis`) |
| `.env.example` | The secrets listed in `secretRef`, with their description |

Components with a route in `gateway.routes` get a host port (8080, 8081, ...). Authentication is off
(`AUTH_MODE=none`).

## Not yet

- Manifests fetched from the catalog over HTTP (today: a local folder)
- `gateway.yaml` (routes, JWT validation), `replicas`, `provider`
- Resource types `llm` and `object-storage` (reported as an error)
- Production platforms
