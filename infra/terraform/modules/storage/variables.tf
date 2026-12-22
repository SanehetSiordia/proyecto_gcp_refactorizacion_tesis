variable "project_id" {
  description = "ID del proyecto de GCP."
  type        = string
}

variable "region" {
  description = "Región del bucket."
  type        = string
}

variable "nombre" {
  description = "Nombre del bucket. Es único en todo Google Cloud."
  type        = string
}

variable "kms_key_id" {
  description = "ID de la llave que cifra los objetos (CMEK)."
  type        = string
}

variable "retencion_dias" {
  description = "Días en los que un objeto no se puede borrar ni reemplazar."
  type        = number
  default     = 90
}

variable "deletion_policy" {
  description = "PREVENT impide que Terraform destruya el bucket."
  type        = string
  default     = "PREVENT"
}

variable "labels" {
  description = "Etiquetas adicionales del bucket."
  type        = map(string)
  default     = {}
}

variable "accesos" {
  description = "Permisos sobre el bucket, por nombre."
  type = map(object({
    rol     = string
    miembro = string
  }))
  default = {}
}
