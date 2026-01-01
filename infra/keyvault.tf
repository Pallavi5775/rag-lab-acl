resource "azurerm_key_vault" "kv" {
  name                = var.key_vault_name
  location            = var.location
  resource_group_name = azurerm_resource_group.rg.name

  tenant_id = "02d12ae6-ae4a-48fc-ba3a-03e9dcc7cad8"
  sku_name  = "standard"

  purge_protection_enabled   = true
  soft_delete_retention_days = 7

  enable_rbac_authorization = false
}



resource "azurerm_key_vault_access_policy" "terraform" {
  key_vault_id = azurerm_key_vault.kv.id
  tenant_id    = "02d12ae6-ae4a-48fc-ba3a-03e9dcc7cad8"
  object_id    = data.azurerm_client_config.current.object_id

  secret_permissions = [
    "Get",
    "Set",
    "List",
    "Delete"
  ]
}
resource "azurerm_key_vault_access_policy" "aci" {
  depends_on = [azurerm_container_group.rag]

  key_vault_id = azurerm_key_vault.kv.id
  tenant_id    = "02d12ae6-ae4a-48fc-ba3a-03e9dcc7cad8"
  object_id    = azurerm_container_group.rag.identity[0].principal_id

  secret_permissions = [
    "Get",
    "List"
  ]
}
