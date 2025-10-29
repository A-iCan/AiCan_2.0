terraform {
  required_version = ">= 1.5.0"
  required_providers {
    azurerm = { source = "hashicorp/azurerm", version = "~> 3.109" }
  }
}
provider "azurerm" { features {} }

variable "prefix" { type = string }
variable "location" { type = string  default = "westus2" }
variable "resource_group_name" { type = string }

resource "azurerm_redis_cache" "aican" {
  name                = "${var.prefix}-aican-redis"
  location            = var.location
  resource_group_name = var.resource_group_name
  capacity            = 1
  family              = "C"
  sku_name            = "Standard"
  enable_non_ssl_port = false   # TLS only
  minimum_tls_version = "1.2"

  redis_configuration {
    notify_keyspace_events = "Ex"
  }
}

output "redis_url" {
  # Build a rediss:// URL (TLS) with primary key
  value = "rediss://:${azurerm_redis_cache.aican.primary_access_key}@${azurerm_redis_cache.aican.hostname}:6380/0"
  sensitive = true
}

