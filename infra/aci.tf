resource "azurerm_container_group" "rag" {
  name                = "guardedrag-aci"
  location            = var.location
  resource_group_name = azurerm_resource_group.rg.name
  os_type             = "Linux"

  identity {
    type = "SystemAssigned"
  }

  image_registry_credential {
    server   = azurerm_container_registry.acr.login_server
    username = azurerm_container_registry.acr.admin_username
    password = azurerm_container_registry.acr.admin_password
  }

  container {
    name   = "rag-api"
    image  = "${azurerm_container_registry.acr.login_server}/rag-api:latest"
    cpu    = 1
    memory = 2

    ports {
      port     = 8000
      protocol = "TCP"
    }

    environment_variables = {
      KEY_VAULT_URL = azurerm_key_vault.kv.vault_uri
    }
  }

  ip_address_type = "Public"
  dns_name_label  = "guardedrag-api"
}
