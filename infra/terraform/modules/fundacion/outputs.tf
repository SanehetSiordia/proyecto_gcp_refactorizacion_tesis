output "apis" {
  description = "APIs administradas por Terraform."
  value       = module.project_base.apis
}

output "bucket_raw" {
  description = "Bucket de los PDF originales."
  value       = module.bucket_raw.nombre
}

output "datasets" {
  description = "Datasets de BigQuery."
  value       = module.bigquery.datasets
}

output "alertas" {
  description = "Alertas de seguridad activas."
  value       = module.monitoring.alertas
}

output "imagenes" {
  description = "Prefijo de las imágenes en Artifact Registry."
  value       = module.imagenes.url
}

output "wif_provider" {
  description = "Provider de Workload Identity para google-github-actions/auth."
  value       = module.github_wif.provider
}
