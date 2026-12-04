resource "azurerm_resource_group" "main" {
  name     = "rg-secure-baseline"
  location = "eastus"
}

# Storage account names are globally unique and lowercase, so this is a placeholder.
resource "azurerm_storage_account" "data" {
    #checkov:skip=CKV_AZURE_33:Queue logging is configured in azurerm_storage_account_queue_properties, which replaces the deprecated inline block; the scanner does not recognise the separate resource 
    #checkov:skip=CKV_AZURE_59:Public network access is disabled with public_network_access = "Disabled"; Checkov 3.4.8 inspects only the deprecated public_network_access_enabled argument. Remove this skip when Checkov recognises the new argument
    # The identity the account uses to reach the encryption key in Key Vault
  identity {
    type         = "UserAssigned"
    identity_ids = [azurerm_user_assigned_identity.storage.id]
  }
  name                     = "securedatademo001"
  resource_group_name      = azurerm_resource_group.main.name
  location                 = azurerm_resource_group.main.location
  account_kind             = "StorageV2"
  account_tier             = "Standard"
  account_replication_type = "GRS"

  # Encryption in transit
  https_traffic_only_enabled = true
  min_tls_version            = "TLS1_2"

  # No public access, and no long-lived access keys: use Azure AD identities
  allow_nested_items_to_be_public = false
  public_network_access           = "Disabled"
  shared_access_key_enabled       = false

  # A second layer of encryption at rest
  infrastructure_encryption_enabled = true

  blob_properties {
    versioning_enabled = true

    delete_retention_policy {
      days = 30
    }

    container_delete_retention_policy {
      days = 30
    }
  }

  # Default-deny network rules; only trusted Azure services may bypass them
  network_rules {
    default_action = "Deny"
    bypass         = ["AzureServices", "Logging", "Metrics"]
  }

    # Shared access signatures expire within a day
  sas_policy {
    expiration_period = "01.00:00:00"
  }

} 
# Audit trail for the Queue service (replaces the deprecated queue_properties block)
resource "azurerm_storage_account_queue_properties" "data"{
  storage_account_id = azurerm_storage_account.data.id

  logging {
    delete                = true
    read                  = true
    write                 = true
    version               = "1.0"
    retention_policy_days = 365
        }
    }