variable "project_id" {
  description = "ID del proyecto de GCP."
  type        = string
}

variable "apis" {
  description = "APIs que deben estar activas en el proyecto."
  type        = set(string)
}
