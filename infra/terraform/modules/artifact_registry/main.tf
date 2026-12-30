resource "google_artifact_registry_repository" "this" {
  #checkov:skip=CKV_GCP_84:Las imágenes solo tienen código; los datos clínicos nunca entran a una imagen

  project       = var.project_id
  location      = var.region
  repository_id = var.nombre
  description   = var.descripcion
  format        = "DOCKER"
  labels        = var.labels

  # Una etiqueta publicada no se puede mover a otra imagen.
  docker_config {
    immutable_tags = true
  }

  vulnerability_scanning_config {
    enablement_config = var.escaneo_vulnerabilidades ? "INHERITED" : "DISABLED"
  }

  cleanup_policy_dry_run = false

  # Borra las imágenes sin etiqueta (capas de builds intermedios).
  cleanup_policies {
    id     = "borrar-sin-etiqueta"
    action = "DELETE"
    condition {
      tag_state  = "UNTAGGED"
      older_than = "${var.dias_sin_etiqueta * 86400}s"
    }
  }

  # Siempre conserva las últimas versiones, aunque sean viejas.
  cleanup_policies {
    id     = "conservar-recientes"
    action = "KEEP"
    most_recent_versions {
      keep_count = var.versiones_conservadas
    }
  }
}

resource "google_artifact_registry_repository_iam_member" "this" {
  for_each = var.accesos

  project    = var.project_id
  location   = var.region
  repository = google_artifact_registry_repository.this.name
  role       = each.value.rol
  member     = each.value.miembro
}
