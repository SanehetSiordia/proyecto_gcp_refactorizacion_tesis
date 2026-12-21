variable "project_id" {
  description = "ID del proyecto de GCP."
  type        = string
}

variable "cuentas" {
  description = "Cuentas de servicio y sus roles a nivel de proyecto."
  type = map(object({
    descripcion = string
    roles       = optional(set(string), [])
  }))
}
