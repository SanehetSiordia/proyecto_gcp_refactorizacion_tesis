variable "project_id" {
  description = "ID del proyecto de GCP."
  type        = string
}

variable "correo" {
  description = "Correo que recibe las alertas."
  type        = string
  sensitive   = true
}

variable "servicios_auditados" {
  description = "Servicios que registran quién lee y escribe datos."
  type        = set(string)
}

variable "retencion_dias" {
  description = "Días que se conservan los registros del bucket _Default."
  type        = number
  default     = 365
}

variable "alertas" {
  description = "Alertas de seguridad: un correo cuando un registro cumple el filtro."
  type = map(object({
    titulo = string
    filtro = string
    accion = string
  }))
}
