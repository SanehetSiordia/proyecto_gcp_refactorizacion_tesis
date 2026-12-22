variable "project_id" {
  description = "ID del proyecto de GCP."
  type        = string
}

variable "region" {
  description = "Región del llavero. Debe ser la misma que la de los datos."
  type        = string
}

variable "llavero" {
  description = "Nombre del llavero. Es permanente: GCP no permite borrarlo."
  type        = string
}

variable "llaves" {
  description = "Nombres de las llaves de cifrado (CMEK)."
  type        = set(string)
}

variable "rotacion_dias" {
  description = "Días entre rotaciones automáticas."
  type        = number
  default     = 90

  validation {
    condition     = var.rotacion_dias >= 1 && var.rotacion_dias <= 90
    error_message = "La rotación debe ser de 1 a 90 días."
  }
}

variable "deletion_policy" {
  description = "PREVENT impide que Terraform destruya las llaves."
  type        = string
  default     = "PREVENT"
}
