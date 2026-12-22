terraform {
  backend "gcs" {
    bucket                      = "tesis-dbvector-llms-dev-tfstate"
    prefix                      = "envs/dev"
    impersonate_service_account = "sa-terraform@tesis-dbvector-llms-dev.iam.gserviceaccount.com"
  }
}
