variable "project_id" {
  description = "ID del proyecto de GCP."
  type        = string
}

variable "region" {
  description = "Región de los recursos."
  type        = string
}

variable "correo_alertas" {
  description = "Correo que recibe las alertas de seguridad."
  type        = string
  sensitive   = true
}

variable "apis_extra" {
  description = "APIs adicionales a las de la fundación (por ejemplo, las de facturación en prod)."
  type        = set(string)
  default     = []
}

variable "retencion_raw_dias" {
  description = "Días en los que un PDF del bucket raw no se puede borrar."
  type        = number
}

variable "expiracion_tablas_dias" {
  description = "Días hasta que se borra una tabla nueva de BigQuery. null = nunca."
  type        = number
  default     = null
}

variable "retencion_logs_dias" {
  description = "Días que se conservan los registros del bucket _Default."
  type        = number
}

variable "github" {
  description = "Repositorio de GitHub cuyos workflows pueden autenticarse, por ID numérico."
  type = object({
    repositorio_id  = string
    propietario_id  = string
    refs_permitidas = list(string)
  })
}

variable "escaneo_vulnerabilidades" {
  description = "Escanea las imágenes al subirlas a Artifact Registry."
  type        = bool
}
