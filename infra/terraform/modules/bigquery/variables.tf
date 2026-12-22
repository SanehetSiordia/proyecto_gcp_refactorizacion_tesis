variable "project_id" {
  description = "ID del proyecto de GCP."
  type        = string
}

variable "region" {
  description = "Región de los datasets."
  type        = string
}

variable "kms_key_id" {
  description = "ID de la llave que cifra las tablas (CMEK)."
  type        = string
}

variable "datasets" {
  description = "Datasets con las cuentas que pueden escribir o leer."
  type = map(object({
    descripcion = string
    escritores  = optional(list(string), [])
    lectores    = optional(list(string), [])
  }))
}

variable "expiracion_tablas_dias" {
  description = "Días hasta que se borra una tabla nueva. null = nunca."
  type        = number
  default     = null
}

variable "deletion_policy" {
  description = "PREVENT impide que Terraform destruya los datasets."
  type        = string
  default     = "PREVENT"
}
