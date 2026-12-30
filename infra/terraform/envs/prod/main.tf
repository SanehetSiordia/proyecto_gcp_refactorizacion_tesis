module "budget_cuenta" {
  source = "../../modules/budget"

  billing_account = var.billing_account
  nombre          = "ehr-fases-1-4"
  monto_mxn       = 200
}

module "fundacion" {
  source = "../../modules/fundacion"

  project_id     = var.project_id
  region         = var.region
  correo_alertas = var.correo_alertas

  # Solo main publica imágenes en prod.
  github = {
    repositorio_id  = "1477253037"
    propietario_id  = "113056150"
    refs_permitidas = ["refs/heads/main"]
  }
  escaneo_vulnerabilidades = true

  apis_extra = [
    "billingbudgets.googleapis.com",
    "cloudbilling.googleapis.com",
  ]

  retencion_raw_dias  = 90
  retencion_logs_dias = 365
}
