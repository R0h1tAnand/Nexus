# Azure Bastion: the one sanctioned way in. Lab VMs have no public IPs
# (see lab_hosts/main.tf) — connect via `az network bastion rdp/ssh`
# or the Azure Portal's Bastion blade, never direct RDP/SSH from the
# internet.

resource "azurerm_public_ip" "bastion" {
  name                = "nexus-bastion-pip"
  location            = var.location
  resource_group_name = var.resource_group_name
  allocation_method   = "Static"
  sku                 = "Standard"
}

resource "azurerm_bastion_host" "nexus" {
  name                = "nexus-bastion"
  location            = var.location
  resource_group_name = var.resource_group_name
  sku                 = "Basic"

  ip_configuration {
    name                 = "bastion-ipconfig"
    subnet_id            = var.bastion_subnet_id
    public_ip_address_id = azurerm_public_ip.bastion.id
  }
}
