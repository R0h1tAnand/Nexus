variable "location" {
  description = "Azure region for the lab."
  type        = string
  default     = "eastus"
}

variable "lab_profile" {
  description = "light (DC01 + WS01 + FS01 + LNX01) or full (adds WS02 + DC02 child domain)."
  type        = string
  default     = "light"

  validation {
    condition     = contains(["light", "full"], var.lab_profile)
    error_message = "lab_profile must be 'light' or 'full'."
  }
}

variable "admin_username" {
  description = "Local administrator username for lab VMs (domain accounts are provisioned by Ansible, not Terraform)."
  type        = string
  default     = "nexusadmin"
}

variable "admin_password" {
  description = "Local administrator password for lab VMs. Set via TF_VAR_admin_password or a .tfvars file that is never committed (see .gitignore)."
  type        = string
  sensitive   = true
}
