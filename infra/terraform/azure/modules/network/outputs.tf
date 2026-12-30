output "vnet_name" {
  value = azurerm_virtual_network.nexus.name
}

output "lab_subnet_id" {
  value = azurerm_subnet.lab.id
}

output "bastion_subnet_id" {
  value = azurerm_subnet.bastion.id
}
