output "resource_group_name" {
  value = azurerm_resource_group.nexus.name
}

output "bastion_connect_command" {
  description = "Use Azure Bastion (no public IPs are assigned to lab VMs) to connect."
  value       = module.bastion.connect_instructions
}

output "lab_host_private_ips" {
  value = module.lab_hosts.private_ips
}

output "ansible_inventory_hint" {
  description = "Map these private IPs into infra/ansible/inventory/<profile>.ini before running the playbook against this environment."
  value       = "See infra/ansible/inventory/${var.lab_profile}.ini — update ansible_host values to match lab_host_private_ips."
}
