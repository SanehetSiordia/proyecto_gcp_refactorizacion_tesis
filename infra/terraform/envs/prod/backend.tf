terraform {
  backend "gcs" {
    bucket                      = "tesis-dbvector-llms-tfstate"
    prefix                      = "envs/prod"
    impersonate_service_account = "sa-terraform@tesis-dbvector-llms.iam.gserviceaccount.com"
  }
}
