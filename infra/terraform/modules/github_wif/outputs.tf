output "provider" {
  description = "Nombre completo del provider, para workload_identity_provider en google-github-actions/auth."
  value       = google_iam_workload_identity_pool_provider.this.name
}

output "principal_repositorio" {
  description = "Todos los workflows aceptados del repositorio, en formato de miembro de IAM."
  value       = "principalSet://iam.googleapis.com/${google_iam_workload_identity_pool.this.name}/attribute.repo_id/${var.repositorio_id}"
}
