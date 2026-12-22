resource "google_project_service" "this" {
  for_each = var.apis

  project = var.project_id
  service = each.value

  # Quitar una API de la lista no la apaga en GCP.
  disable_on_destroy = false
}
