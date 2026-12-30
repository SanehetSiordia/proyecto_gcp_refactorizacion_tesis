# Igual que prod, con datos sintéticos y plazos cortos para poder limpiar.
module "fundacion" {
  source = "../../modules/fundacion"

  project_id     = var.project_id
  region         = var.region
  correo_alertas = var.correo_alertas

  # En dev cualquier rama puede publicar; sin escaneo para no pagar por cada prueba.
  github = {
    repositorio_id  = "1477253037"
    propietario_id  = "113056150"
    refs_permitidas = []
  }
  escaneo_vulnerabilidades = false

  retencion_raw_dias     = 1
  expiracion_tablas_dias = 7
  retencion_logs_dias    = 30
}
