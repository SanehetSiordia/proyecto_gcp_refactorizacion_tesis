# Igual que prod, con datos sintéticos y plazos cortos para poder limpiar.
module "fundacion" {
  source = "../../modules/fundacion"

  project_id     = var.project_id
  region         = var.region
  correo_alertas = var.correo_alertas

  retencion_raw_dias     = 1
  expiracion_tablas_dias = 7
  retencion_logs_dias    = 30
}
