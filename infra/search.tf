resource "azurerm_search_service" "search" {
  name                = var.search_service_name
  location            = var.location
  resource_group_name = azurerm_resource_group.rg.name

  sku             = "standard"
  replica_count   = 1
  partition_count = 1
}
