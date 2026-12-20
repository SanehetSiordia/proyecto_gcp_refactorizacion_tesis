variable "billing_account" {
  description = "ID de la cuenta de facturación. Nunca se escribe en el repositorio."
  type        = string
  sensitive   = true
}

variable "nombre" {
  description = "Nombre visible del presupuesto."
  type        = string
}

variable "monto_mxn" {
  description = "Monto mensual en pesos mexicanos."
  type        = number
}

variable "umbrales" {
  description = "Fracciones del monto que disparan una alerta."
  type        = list(number)
  default     = [0.5, 0.9, 1.0]
}
