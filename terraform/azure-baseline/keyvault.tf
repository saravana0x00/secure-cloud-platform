data "azurerm_client_config" "current" {}

# Identity the storage account uses to reach the key
resource "azurerm_user_assigned_identity" "storage" {
  name                = "id-storage-cmk"
    location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
}

resource "azurerm_key_vault" "cmk" {
  name                = "kv-secure-baseline-cmk"
  location            = azurerm_storage_account.data.location
  resource_group_name = azurerm_storage_account.data.resource_group_name
  tenant_id           = data.azurerm_client_config.current.tenant_id
  sku_name            = "premium"

  rbac_authorization_enabled = true
  purge_protection_enabled   = true
  soft_delete_retention_days = 90

  public_network_access_enabled = false
  network_acls {
    default_action = "Deny"
    bypass         = "AzureServices"
  }
}

# Whoever runs Terraform needs permission to create the key
resource "azurerm_role_assignment" "deployer_crypto_officer" {
  scope                = azurerm_key_vault.cmk.id
  role_definition_name = "Key Vault Crypto Officer"
  principal_id         = data.azurerm_client_config.current.object_id
}

# The storage identity may only wrap and unwrap with the key, nothing else
resource "azurerm_role_assignment" "storage_crypto_user" {
  scope                = azurerm_key_vault.cmk.id
  role_definition_name = "Key Vault Crypto Service Encryption User"
  principal_id         = azurerm_user_assigned_identity.storage.principal_id
}

resource "azurerm_key_vault_key" "storage" {
  name            = "storage-cmk"
  key_vault_id    = azurerm_key_vault.cmk.id
  key_type        = "RSA-HSM"
  key_size        = 3072
  key_opts        = ["wrapKey", "unwrapKey"]
  expiration_date = "2027-12-31T00:00:00Z"

  depends_on = [azurerm_role_assignment.deployer_crypto_officer]
}

# Tell the storage account to encrypt with the customer-managed key
resource "azurerm_storage_account_customer_managed_key" "data" {
  storage_account_id        = azurerm_storage_account.data.id
  key_vault_id              = azurerm_key_vault.cmk.id
  key_name                  = azurerm_key_vault_key.storage.name
  user_assigned_identity_id = azurerm_user_assigned_identity.storage.id

  depends_on = [azurerm_role_assignment.storage_crypto_user]
}

# The only path to the vault is a private address inside the same private network
resource "azurerm_private_endpoint" "key_vault" {
  name                = "pe-key-vault"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  subnet_id           = azurerm_subnet.private_endpoints.id

  private_service_connection {
    name                           = "psc-key-vault"
    private_connection_resource_id = azurerm_key_vault.cmk.id
    subresource_names              = ["vault"]
    is_manual_connection           = false
  }
}