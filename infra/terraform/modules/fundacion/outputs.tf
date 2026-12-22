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
