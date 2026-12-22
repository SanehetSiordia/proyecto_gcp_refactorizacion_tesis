# Cuenta interna con la que BigQuery usa la llave.
data "google_bigquery_default_service_account" "bq" {
  project = var.project_id
}

resource "google_kms_crypto_key_iam_member" "bq" {
  crypto_key_id = var.kms_key_id
  role          = "roles/cloudkms.cryptoKeyEncrypterDecrypter"
  member        = data.google_bigquery_default_service_account.bq.member
}

resource "google_bigquery_dataset" "this" {
  for_each = var.datasets

  project     = var.project_id
  dataset_id  = each.key
  description = each.value.descripcion
  location    = var.region

  delete_contents_on_destroy  = false
  default_table_expiration_ms = var.expiracion_tablas_dias == null ? null : var.expiracion_tablas_dias * 86400000
  deletion_policy             = var.deletion_policy

  default_encryption_configuration {
    kms_key_name = var.kms_key_id
  }

  # Lista completa de accesos: lo que no esté aquí, Terraform lo quita.
  access {
    role          = "OWNER"
    special_group = "projectOwners"
  }

  dynamic "access" {
    for_each = each.value.escritores

    content {
      role          = "WRITER"
      user_by_email = access.value
    }
  }

  dynamic "access" {
    for_each = each.value.lectores

    content {
      role          = "READER"
      user_by_email = access.value
    }
  }

  # BigQuery necesita que su cuenta interna ya pueda usar la llave.
  depends_on = [google_kms_crypto_key_iam_member.bq]
}
