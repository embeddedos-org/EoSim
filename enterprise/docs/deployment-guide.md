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
kubectl apply -f enterprise/k8s/
```

This creates the `eosim` namespace and everything in it. The Helm chart in
`enterprise/helm/` has no templates yet: `helm install` would create a release
without any resources.

## Configuration
| Variable | Description | Default |
|----------|-------------|---------|
| EOS_LICENSE_KEY | Enterprise license | required |
| SSO_ENABLED | Enable SSO/SAML | false |
| LOG_LEVEL | Logging level | info |
