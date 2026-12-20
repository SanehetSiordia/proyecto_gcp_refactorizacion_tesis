module "project_base" {
  source = "../../modules/project_base"

  project_id = var.project_id

  apis = [
    "bigquery.googleapis.com",
    "billingbudgets.googleapis.com",
    "cloudbilling.googleapis.com",
    "cloudkms.googleapis.com",
    "cloudresourcemanager.googleapis.com",
    "iam.googleapis.com",
    "iamcredentials.googleapis.com",
    "logging.googleapis.com",
    "monitoring.googleapis.com",
    "serviceusage.googleapis.com",
    "storage.googleapis.com",
  ]
}

module "budget_cuenta" {
  source = "../../modules/budget"

  billing_account = var.billing_account
  nombre          = "ehr-fases-1-4"
  monto_mxn       = 200
}

module "kms" {
  source = "../../modules/kms"

  project_id = var.project_id
  region     = var.region
  llavero    = "ehr"
  llaves     = ["raw"]

  depends_on = [module.project_base]
}

module "bucket_raw" {
  source = "../../modules/storage"

  project_id = var.project_id
  region     = var.region
  nombre     = "${var.project_id}-ehr-raw"
  kms_key_id = module.kms.llaves["raw"]

  labels = {
    componente = "raw"
    fase       = "archivo"
  }
}
