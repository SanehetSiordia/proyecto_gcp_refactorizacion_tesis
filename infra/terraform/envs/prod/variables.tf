variable "project_id" {
  description = "ID del proyecto de GCP."
  type        = string
}

variable "region" {
  description = "Región única del proyecto (ADR-000)."
  type        = string
  default     = "us-central1"

  validation {
    condition     = var.region == "us-central1"
    error_message = "ADR-000 fija la región en us-central1."
  }
}

variable "env" {
  description = "Ambiente: dev o prod."
  type        = string

  validation {
    condition     = contains(["dev", "prod"], var.env)
    error_message = "El ambiente debe ser dev o prod."
  }
}

variable "billing_account" {
  description = "ID de la cuenta de facturación. Solo en terraform.tfvars."
  type        = string
  sensitive   = true
}

variable "correo_alertas" {
  description = "Correo que recibe las alertas. Solo en terraform.tfvars."
  type        = string
  sensitive   = true
}
