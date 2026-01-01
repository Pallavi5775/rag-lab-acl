output "openai_endpoint" {
  value = azurerm_cognitive_account.openai.endpoint
}

output "search_endpoint" {
  value = "https://${azurerm_search_service.search.name}.search.windows.net"
}

output "key_vault_url" {
  value = azurerm_key_vault.kv.vault_uri
}

output "app_insights_connection_string" {
  value     = azurerm_application_insights.func.connection_string
  sensitive = true
}