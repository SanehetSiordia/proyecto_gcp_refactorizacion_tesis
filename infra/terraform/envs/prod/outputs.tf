output "apis" {
  description = "APIs administradas por Terraform."
  value       = module.fundacion.apis
}

output "bucket_raw" {
  description = "Bucket de los PDF originales."
  value       = module.fundacion.bucket_raw
}

output "datasets" {
  description = "Datasets de BigQuery."
  value       = module.fundacion.datasets
}

output "alertas" {
  description = "Alertas de seguridad activas."
  value       = module.fundacion.alertas
}

output "imagenes" {
  description = "Prefijo de las imágenes en Artifact Registry."
  value       = module.fundacion.imagenes
}

output "wif_provider" {
  description = "Provider de Workload Identity para google-github-actions/auth."
  value       = module.fundacion.wif_provider
}
