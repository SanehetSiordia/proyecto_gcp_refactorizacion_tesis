variable "project_id" {
  description = "ID del proyecto de GCP."
  type        = string
}

variable "region" {
  description = "Región del repositorio. Debe ser la misma que la de Cloud Run."
  type        = string
}

variable "nombre" {
  description = "Nombre del repositorio de imágenes."
  type        = string
}

variable "descripcion" {
  description = "Para qué sirve el repositorio."
  type        = string
}

variable "labels" {
  description = "Etiquetas del repositorio."
  type        = map(string)
  default     = {}
}

variable "escaneo_vulnerabilidades" {
  description = "Escanea cada imagen al subirla (Artifact Analysis cobra por imagen escaneada)."
  type        = bool
}

variable "dias_sin_etiqueta" {
  description = "Días tras los que se borra una imagen sin etiqueta."
  type        = number
  default     = 7
}

variable "versiones_conservadas" {
  description = "Imágenes más recientes que nunca se borran."
  type        = number
  default     = 10
}

variable "accesos" {
  description = "Permisos sobre el repositorio, por nombre."
  type = map(object({
    rol     = string
    miembro = string
  }))
  default = {}
}
