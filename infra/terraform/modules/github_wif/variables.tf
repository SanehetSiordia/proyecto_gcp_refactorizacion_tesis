variable "project_id" {
  description = "ID del proyecto de GCP."
  type        = string
}

variable "pool_id" {
  description = "ID del pool. GCP no permite reusarlo hasta 30 días después de borrarlo."
  type        = string
  default     = "github"
}

variable "repositorio_id" {
  description = "ID numérico del repositorio de GitHub (gh api repos/<dueño>/<repo> --jq .id)."
  type        = string

  validation {
    condition     = can(regex("^[0-9]+$", var.repositorio_id))
    error_message = "Debe ser el ID numérico, no el nombre."
  }
}

variable "propietario_id" {
  description = "ID numérico del dueño del repositorio (gh api repos/<dueño>/<repo> --jq .owner.id)."
  type        = string

  validation {
    condition     = can(regex("^[0-9]+$", var.propietario_id))
    error_message = "Debe ser el ID numérico, no el nombre."
  }
}

variable "refs_permitidas" {
  description = "Ramas o etiquetas que pueden autenticarse (por ejemplo refs/heads/main). Vacía = todas."
  type        = list(string)

  validation {
    condition     = alltrue([for r in var.refs_permitidas : can(regex("^refs/(heads|tags)/[A-Za-z0-9._/-]+$", r))])
    error_message = "Cada ref debe tener la forma refs/heads/<rama> o refs/tags/<etiqueta>."
  }
}
