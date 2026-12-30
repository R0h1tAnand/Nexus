# VM fleet for the lab. "light" profile = 4 VMs (~7GB total RAM, modest
# Standard_B2s/B1s sizes); "full" adds WS02 + a child DC. Windows hosts use
# the Windows Server/11 evaluation marketplace images (no license cost;
# time-limited — fine for a disposable lab torn down between engagements).

locals {
  light_hosts = {
    dc01  = { role = "domain-controller",       size = "Standard_B2s", windows = true,  ip = "10.20.0.10" }
    ws01  = { role = "workstation-foothold",     size = "Standard_B2s", windows = true,  ip = "10.20.0.20" }
    fs01  = { role = "file-server",              size = "Standard_B2s", windows = true,  ip = "10.20.0.30" }
    lnx01 = { role = "linux-services",           size = "Standard_B1s", windows = false, ip = "10.20.0.40" }
  }

  full_extra_hosts = {
    ws02 = { role = "workstation",               size = "Standard_B2s", windows = true, ip = "10.20.0.21" }
    dc02 = { role = "child-domain-controller",   size = "Standard_B2s", windows = true, ip = "10.20.0.11" }
  }

  hosts = var.lab_profile == "full" ? merge(local.light_hosts, local.full_extra_hosts) : local.light_hosts
}

resource "azurerm_network_interface" "host" {
  for_each            = local.hosts
  name                = "nexus-${each.key}-nic"
  location            = var.location
  resource_group_name = var.resource_group_name

  ip_configuration {
    name                          = "internal"
    subnet_id                     = var.subnet_id
    private_ip_address_allocation = "Static"
    private_ip_address            = each.value.ip
    # No public_ip_address_id — Bastion-only access, per SECURITY.md.
  }
}

resource "azurerm_windows_virtual_machine" "host" {
  for_each            = { for k, v in local.hosts : k => v if v.windows }
  name                = "nexus-${each.key}"
  resource_group_name = var.resource_group_name
  location            = var.location
  size                = each.value.size
  admin_username      = var.admin_username
  admin_password      = var.admin_password
  network_interface_ids = [azurerm_network_interface.host[each.key].id]

  os_disk {
    caching              = "ReadWrite"
    storage_account_type = "Standard_LRS"
  }

  source_image_reference {
    publisher = "MicrosoftWindowsServer"
    offer     = strcontains(each.value.role, "workstation") ? "Windows-11" : "WindowsServer"
    sku       = strcontains(each.value.role, "workstation") ? "win11-23h2-ent" : "2022-datacenter-azure-edition"
    version   = "latest"
  }

  tags = {
    nexus_role = each.value.role
  }
}

resource "azurerm_linux_virtual_machine" "host" {
  for_each            = { for k, v in local.hosts : k => v if !v.windows }
  name                = "nexus-${each.key}"
  resource_group_name = var.resource_group_name
  location            = var.location
  size                = each.value.size
  admin_username      = var.admin_username
  network_interface_ids = [azurerm_network_interface.host[each.key].id]

  admin_ssh_key {
    username   = var.admin_username
    public_key = file("~/.ssh/id_rsa.pub") # swap for your own key or an azurerm_ssh_public_key resource
  }

  os_disk {
    caching              = "ReadWrite"
    storage_account_type = "Standard_LRS"
  }

  source_image_reference {
    publisher = "Canonical"
    offer     = "0001-com-ubuntu-server-jammy"
    sku       = "22_04-lts-gen2"
    version   = "latest"
  }

  tags = {
    nexus_role = each.value.role
  }
}
