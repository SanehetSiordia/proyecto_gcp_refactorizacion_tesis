output "apis" {
  description = "APIs administradas por Terraform."
  value       = sort([for s in google_project_service.this : s.service])
}
