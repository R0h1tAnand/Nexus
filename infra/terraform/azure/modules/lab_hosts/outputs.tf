output "private_ips" {
  value = { for k, v in local.hosts : k => v.ip }
}
