# Simulation Server — Enterprise Deployment Guide

## Prerequisites
- Docker 24+ / Kubernetes 1.28+
- EoS Enterprise License Key
- SSO/LDAP configured (optional)

## Docker Deployment
```bash
cd enterprise/eosim/docker
docker-compose up -d
```

## Kubernetes Deployment
```bash
cd enterprise/eosim/helm
helm install eos-eosim . -f values.yaml -n eos-enterprise
```

## Configuration
| Variable | Description | Default |
|----------|-------------|---------|
| EOSIM_LOG_LEVEL | Uvicorn log level | info |

EoSim has no license check and no SSO, and the REST API has no authentication.
Put it behind a proxy that authenticates requests.
