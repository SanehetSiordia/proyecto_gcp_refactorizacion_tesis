provider "google" {
  project                     = var.project_id
  region                      = var.region
  impersonate_service_account = "sa-terraform@${var.project_id}.iam.gserviceaccount.com"

  default_labels = {
    env    = var.env
    origen = "terraform"
  }
}
