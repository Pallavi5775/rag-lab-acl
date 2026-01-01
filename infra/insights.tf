resource "azurerm_application_insights" "func" {
  name                = "guardedrag-func-ai"
  location            = var.location
  resource_group_name = azurerm_resource_group.rg.name
  application_type    = "web"

  workspace_id = azurerm_log_analytics_workspace.logs.id
}


