# necsora-deployer

The *composer* described in `necsora-conventions` (docs/04-composition.md): it reads an
`application.yaml`, validates it, and generates the deployment files.

> Status: v0, local development only.

## Usage

```bash
pip install -e .            # needs necsora-conventions
necsora-deploy application.yaml --catalog http://localhost:8080 -o deploy
IDENTITY_SIGNING_KEY=... docker compose -f deploy/docker-compose.yaml up
```

- `--catalog` (or `$NECSORA_CATALOG_URL`): the manifests of the components named with a `version` are
  read from the catalog: `POST /v1/resolutions` picks compatible versions, then `getManifest` fetches
  each one. If the catalog needs a token, put it in `$NECSORA_CATALOG_TOKEN`.
- `--components`: folder with `<name>/component.yaml`, searched before the catalog (offline use, tests).
- Components with a local `source:` are read from that folder and built the way the folder says:
  the `build:` section of its own `docker-compose.yaml` (the service named like the component, or the
  only one with a `build:`), else a `Dockerfile` at its root. With neither, `runtime.image` is used.
- The application is checked with `check_application` first; nothing is written if it is invalid.

## What v0 generates

| Output | Contents |
|---|---|
| `docker-compose.yaml` | One service per component, one local container per resource (`postgres`, `broker` → NATS, `smtp` → Mailpit, `redis`) |
| `.env.example` | The secrets listed in `secretRef`, with their description |

Components with a route in `gateway.routes` get a host port (8080, 8081, ...). Authentication is off
(`AUTH_MODE=none`).

## Not yet

- `gateway.yaml` (routes, JWT validation), `replicas`, `provider`
- Resource types `llm` and `object-storage` (reported as an error)
- Production platforms
