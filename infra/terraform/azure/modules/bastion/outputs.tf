output "connect_instructions" {
  value = "az network bastion rdp --name nexus-bastion --resource-group <rg> --target-resource-id <vm-id>  (or ssh for Linux hosts)"
}
