output "apis" {
  description = "APIs administradas por Terraform."
  value       = module.project_base.apis
}

output "bucket_raw" {
  description = "Bucket de los PDF originales."
  value       = module.bucket_raw.nombre
}
