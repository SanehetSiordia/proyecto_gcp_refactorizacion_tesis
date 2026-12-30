locals {
  # Solo el repositorio y su dueño, por ID numérico: si alguien crea otro
  # repositorio con el mismo nombre, sus tokens no se aceptan.
  condiciones = concat(
    [
      "assertion.repository_id == '${var.repositorio_id}'",
      "assertion.repository_owner_id == '${var.propietario_id}'",
    ],
    length(var.refs_permitidas) > 0 ? [
      "assertion.ref in [${join(", ", [for r in var.refs_permitidas : "'${r}'"])}]",
    ] : [],
  )
}

resource "google_iam_workload_identity_pool" "this" {
  project                   = var.project_id
  workload_identity_pool_id = var.pool_id
  display_name              = "GitHub Actions"
  description               = "Identidades de los workflows del repositorio del proyecto"
}

resource "google_iam_workload_identity_pool_provider" "this" {
  #checkov:skip=CKV_GCP_125:La condición usa repository_id y repository_owner_id (IDs fijos), más seguros que assertion.sub con el nombre

  project                            = var.project_id
  workload_identity_pool_id          = google_iam_workload_identity_pool.this.workload_identity_pool_id
  workload_identity_pool_provider_id = "github-oidc"
  display_name                       = "GitHub OIDC"

  attribute_mapping = {
    "google.subject"       = "assertion.sub"
    "attribute.repository" = "assertion.repository"
    "attribute.repo_id"    = "assertion.repository_id"
    "attribute.ref"        = "assertion.ref"
    "attribute.workflow"   = "assertion.workflow_ref"
  }

  attribute_condition = join(" && ", local.condiciones)

  oidc {
    issuer_uri = "https://token.actions.githubusercontent.com"
  }
}
