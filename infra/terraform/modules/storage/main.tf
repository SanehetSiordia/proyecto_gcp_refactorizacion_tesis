# Cuenta interna con la que Cloud Storage usa la llave.
data "google_storage_project_service_account" "gcs" {
  project = var.project_id
}

resource "google_kms_crypto_key_iam_member" "gcs" {
  crypto_key_id = var.kms_key_id
  role          = "roles/cloudkms.cryptoKeyEncrypterDecrypter"
  member        = data.google_storage_project_service_account.gcs.member
}

resource "google_storage_bucket" "this" {
  #checkov:skip=CKV_GCP_62:Los accesos se registran con Data Access audit logs

  project       = var.project_id
  name          = var.nombre
  location      = var.region
  storage_class = "COLDLINE"
  labels        = var.labels

  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = false
  deletion_policy             = var.deletion_policy

  encryption {
    default_kms_key_name = var.kms_key_id
  }

  versioning {
    enabled = true
  }

  # Sin bloqueo definitivo: el plazo todavía se puede ajustar.
  retention_policy {
    retention_period = var.retencion_dias * 86400
    is_locked        = false
  }

  # Permite recuperar lo borrado durante 7 días.
  soft_delete_policy {
    retention_duration_seconds = 7 * 86400
  }

  # El bucket necesita que su cuenta interna ya pueda usar la llave.
  depends_on = [google_kms_crypto_key_iam_member.gcs]
}

resource "google_storage_bucket_iam_member" "this" {
  for_each = var.accesos

  bucket = google_storage_bucket.this.name
  role   = each.value.rol
  member = each.value.miembro
}
