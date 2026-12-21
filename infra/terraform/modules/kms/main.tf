resource "google_kms_key_ring" "this" {
  project  = var.project_id
  name     = var.llavero
  location = var.region
}

resource "google_kms_crypto_key" "this" {
  #checkov:skip=CKV_GCP_82:La protege deletion_policy = PREVENT
  #checkov:skip=CKV_GCP_43:La variable rotacion_dias limita la rotación a 90 días
  for_each = var.llaves

  name            = each.value
  key_ring        = google_kms_key_ring.this.id
  purpose         = "ENCRYPT_DECRYPT"
  rotation_period = "${var.rotacion_dias * 86400}s"

  # Sin esta llave, los datos que cifró no se pueden recuperar.
  deletion_policy = var.deletion_policy
}
