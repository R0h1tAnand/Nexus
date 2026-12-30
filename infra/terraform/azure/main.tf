# NEXUS vulnerable AD lab — Azure provider.
#
# Mirrors the Vagrant "light"/"full" topology on Azure instead of local
# VMs: useful when local hardware is constrained, or to tear the lab down
# completely between engagements with `terraform destroy`. Network access
# is bastion-only (no public IPs on lab VMs) — see bastion.tf.

terraform {
  required_version = ">= 1.6.0"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.100"
    }
  }
}

provider "azurerm" {
  features {}
}

resource "azurerm_resource_group" "nexus" {
  name     = "nexus-lab-${var.lab_profile}"
  location = var.location

  tags = {
    project     = "nexus"
    purpose     = "intentionally-vulnerable-ad-lab"
    destroy_by  = "manual-only"
  }
}

module "network" {
  source              = "./modules/network"
  resource_group_name = azurerm_resource_group.nexus.name
  location             = azurerm_resource_group.nexus.location
}

module "lab_hosts" {
  source              = "./modules/lab_hosts"
  resource_group_name = azurerm_resource_group.nexus.name
  location            = azurerm_resource_group.nexus.location
  subnet_id           = module.network.lab_subnet_id
  lab_profile         = var.lab_profile
  admin_username      = var.admin_username
  admin_password      = var.admin_password
}

module "bastion" {
  source              = "./modules/bastion"
  resource_group_name = azurerm_resource_group.nexus.name
  location            = azurerm_resource_group.nexus.location
  bastion_subnet_id   = module.network.bastion_subnet_id
  vnet_name           = module.network.vnet_name
}
