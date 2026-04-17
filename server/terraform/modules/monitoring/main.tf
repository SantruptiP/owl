resource "helm_release" "kube_prometheus" {
  name             = "monitoring"
  repository       = "https://prometheus-community.github.io/helm-charts"
  chart            = "kube-prometheus-stack"
  namespace        = var.namespace
  create_namespace = true
  version          = "58.0.0"

  values = [<<-YAML
    grafana:
      enabled: true
      adminPassword: "${var.grafana_admin_password}"
      service:
        type: ClusterIP
      sidecar:
        dashboards:
          enabled: true
          searchNamespace: ALL
          label: grafana_dashboard
    prometheus:
      prometheusSpec:
        serviceMonitorSelectorNilUsesHelmValues: false
        podMonitorSelectorNilUsesHelmValues: false
        retention: 15d
        storageSpec:
          volumeClaimTemplate:
            spec:
              accessModes: ["ReadWriteOnce"]
              resources:
                requests:
                  storage: 50Gi
    alertmanager:
      enabled: true
  YAML
  ]
}

# DCGM GPU exporter removed — GPU nodes run on Modal.com, not in EKS
