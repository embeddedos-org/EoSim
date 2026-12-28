# Docker Build & Deployment Guide

This guide covers building and running EoSim with Docker.

---

## The image

The root `Dockerfile` builds one image: the EoSim wheel with the `api` extra
(FastAPI + Uvicorn) and the `qemu-system-*` binaries, on `python:3.11-slim`. It
runs as the non-root `eosim` user (UID and GID 1000) in `/opt/eosim`. There are
no other build targets.

```bash
docker build -t eosim:latest .
```

The image's entrypoint is `eosim`, so the arguments of `docker run` are the
arguments of the `eosim` command:

```bash
docker run --rm eosim:latest list
docker run --rm eosim:latest info stm32h7
docker run --rm eosim:latest validate --all
docker run --rm eosim:latest search nordic
docker run --rm eosim:latest run x86_64-linux --dry-run
```

To run something other than `eosim`, replace the entrypoint:

```bash
docker run --rm --entrypoint python eosim:latest -c "import eosim; print(eosim.__version__)"
docker run --rm -it --entrypoint bash eosim:latest
```

---

## API server

```bash
docker run -d --name eosim-api -p 8080:8080 eosim:latest api
curl http://localhost:8080/health
```

Swagger UI is at `http://localhost:8080/docs`. The endpoints are listed in the
[REST API Guide](rest-api-guide.md). The server has no authentication; put it
behind a proxy that adds it before exposing it.

`eosim api` takes `--host` (default `0.0.0.0`) and `--port` (default 8080). The
log level comes from the `EOSIM_LOG_LEVEL` environment variable (default
`info`). To use another host port, change the mapping: `-p 9090:8080`.

---

## Docker Compose

| Service | Purpose | Port | Profile |
|---------|---------|------|---------|
| `api` | REST API server | 8080 | default |
| `cli` | `eosim` commands | - | `cli` |

```bash
docker compose up -d                 # build the image and start the API server
docker compose logs -f api
docker compose run --rm cli list     # any eosim command
docker compose down
docker compose build --no-cache      # rebuild from scratch
```

The `eosim-data` volume holds `/opt/eosim/out`, where `eosim run` writes its
logs.

---

## Your own platforms

The registry is part of the installed package. Mount a platform directory into
it:

```bash
docker run --rm \
  -v "$PWD/my-board:/usr/local/lib/python3.11/site-packages/eosim/platforms/my-board:ro" \
  eosim:latest info my-board
```

`my-board/` holds a `platform.yml`; see the
[Platform Authoring Guide](platform-authoring.md).

---

## Keeping run output

```bash
docker run --rm -v "$PWD/out:/opt/eosim/out" eosim:latest run x86_64-linux --timeout 30
```

The container writes as UID 1000. On Linux, a host directory owned by another
user needs `sudo chown -R 1000:1000 ./out`.

---

## Read-only root filesystem

```bash
docker run -d --read-only --tmpfs /tmp -p 8080:8080 eosim:latest api
```

---

## Kubernetes

A manifest is in `enterprise/k8s/deployment.yaml`.

---

## Troubleshooting

```bash
docker logs eosim-api                                       # why it stopped
docker inspect --format='{{.State.Health.Status}}' eosim-api
lsof -i :8080                                               # port already in use
```
