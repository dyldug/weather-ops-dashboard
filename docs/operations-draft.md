# Operations runbook - review draft

## Prerequisites

Docker Desktop Kubernetes enabled, kubectl targeting docker-desktop, Helm and Docker CLI. Use a fresh namespace/cluster for a reproduction; don't delete existing database storage to simulate one. The following commands use default for the app and monitoring for the stack. Check `kubectl config current-context` first.

## Application setup

Create a Kubernetes Secret named database-credentials in default using POSTGRES_USER and POSTGRES_PASSWORD. Enter credentials locally or use an ignored credentials file; do not place real values in committed manifests or shell command history. POSTGRES_DB must agree between the database Deployment and backend ConfigMap (weather). If adapting an existing initialized database, changing its Secret does not update the stored database password.

```sh
kubectl apply -f k8s/db-pvc.yaml -f k8s/db-service.yaml -f k8s/db-deployment.yaml
kubectl rollout status deployment/database-deployment --timeout=120s
kubectl get pvc postgres-data
kubectl exec deployment/database-deployment -- sh -c 'pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
kubectl apply -f k8s/backend-configmap.yaml -f k8s/backend-service.yaml -f k8s/backend-deployment.yaml
kubectl rollout status deployment/backend --timeout=120s
kubectl exec deployment/backend -- python -m alembic upgrade head
kubectl exec deployment/backend -- python -m alembic current
kubectl apply -f k8s/frontend-service.yaml -f k8s/frontend-deployment.yaml
kubectl rollout status deployment/frontend --timeout=120s
kubectl port-forward service/frontend-service 8080:80
```

Open http://localhost:8080. Leave the tunnel running. Ctrl+C stops only the tunnel. Pod replacement may disconnect it. All application images must be pullable from GHCR; a local Docker image is not necessarily visible to the Kubernetes node.

Before updating, wait for successful publishing. Apply changed manifests. For unchanged latest references, use `kubectl rollout restart deployment/backend deployment/frontend`. Apply new migrations explicitly. Prefer image SHA tags to select an exact release.

## Monitoring setup

```sh
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update
helm upgrade --install monitoring prometheus-community/kube-prometheus-stack --version 96.2.1 --namespace monitoring --create-namespace --values monitoring/values.yaml
kubectl get pods -n monitoring
kubectl apply -f monitoring/backend-servicemonitor.yaml
kubectl apply -f monitoring/weather-ops-dashboard-configmap.yaml
kubectl port-forward -n monitoring service/monitoring-grafana 3000:80
```

Do not `kubectl apply -f monitoring/` because values.yaml is Helm configuration, not a Kubernetes resource. Grafana is http://localhost:3000. Retrieve its generated admin password locally from its Secret, and never paste it into issues, reports or Git. Prometheus can be inspected with `kubectl port-forward -n monitoring service/monitoring-kube-prometheus-prometheus 9090:9090`.

The dashboard sidecar finds ConfigMaps labelled grafana_dashboard=1. Prometheus finds ServiceMonitors labelled release=monitoring. The backend monitor lives in monitoring and selects the Service in default using its app=backend metadata label. Its endpoint refers to Service port name http. The Service itself selects Pods using app=backend.

Dashboard source is monitoring/dashboards/weather-ops.json. The generated ConfigMap contains a second copy: regenerate it after source edits and preserve the discovery label. Provisioned dashboard edits should be made in the Git source and reapplied; UI-only edits may be overwritten. Monitoring history is temporary until explicit persistence is configured.

## Troubleshooting

| Symptom                        | First check                                                                         |
| ------------------------------ | ----------------------------------------------------------------------------------- |
| ImagePullBackOff               | Pod events, published tag existence, architecture and package access                |
| Site unreachable after rollout | Restart the port-forward and inspect frontend rollout                               |
| Nginx cannot resolve backend   | backend-service exists on 8000 and has ready endpoints                              |
| Weather returns 502            | Backend logs and provider connectivity; don't assume lost data                      |
| Favorites disappear            | Check API response before concluding storage loss; inspect PVC and DB               |
| Metrics missing                | /metrics, Service labels, named port, ServiceMonitor selector, Prometheus target UP |
| Dashboard missing              | ConfigMap label and grafana-sc-dashboard logs; allow reload propagation             |
| CI formatting fails            | Run repository Prettier --write on affected YAML/JSON; review the diff              |

No volumes, Secrets or databases should be deleted as a routine troubleshooting step.
