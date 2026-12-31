terraform {
  required_version = ">= 1.9.0"
}
variable "region" { default = "us-east-1" }
variable "instance_type" { default = "c7g.large" }
# Provision VPC, Compute, Block Storage & Firewall (adapt provider block for AWS/GCP/Bare-Metal)
output "provision_plan" {
  value = "Salathanie IaaS Node (${var.instance_type}) in ${var.region} + 100GB NVMe + WireGuard/NFTables"
}
