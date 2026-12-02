# Private network for the storage account's private endpoint
resource "azurerm_virtual_network" "private" {
  name                = "vnet-secure-baseline"
  address_space       = ["10.1.0.0/16"]
  location            = azurerm_storage_account.data.location
  resource_group_name = azurerm_storage_account.data.resource_group_name
}

resource "azurerm_subnet" "private_endpoints" {
  name                 = "snet-private-endpoints"
  resource_group_name  = azurerm_storage_account.data.resource_group_name
  virtual_network_name = azurerm_virtual_network.private.name
  address_prefixes     = ["10.1.1.0/24"]

  # Without this, NSG rules are not applied to private endpoint traffic
  private_endpoint_network_policies = "Enabled"
}

# Private connection to the blob service of the storage account
resource "azurerm_private_endpoint" "storage_blob" {
  name                = "pe-storage-blob"
  location            = azurerm_storage_account.data.location
  resource_group_name = azurerm_storage_account.data.resource_group_name
  subnet_id           = azurerm_subnet.private_endpoints.id

  private_service_connection {
    name                           = "psc-storage-blob"
    private_connection_resource_id = azurerm_storage_account.data.id
    subresource_names              = ["blob"]
    is_manual_connection           = false
  }
}

# Explicit firewall rules for the private endpoint subnet
resource "azurerm_network_security_group" "private_endpoints" {
  name                = "nsg-private-endpoints"
  location            = azurerm_storage_account.data.location
  resource_group_name = azurerm_storage_account.data.resource_group_name

  security_rule {
    name                       = "allow-https-from-vnet"
    priority                   = 100
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "Tcp"
    source_port_range          = "*"
    destination_port_range     = "443"
    source_address_prefix      = "VirtualNetwork"
    destination_address_prefix = "*"
  }

  security_rule {
    name                       = "deny-all-other-inbound"
    priority                   = 4000
    direction                  = "Inbound"
    access                     = "Deny"
    protocol                   = "*"
    source_port_range          = "*"
    destination_port_range     = "*"
    source_address_prefix      = "*"
    destination_address_prefix = "*"
  }
}

resource "azurerm_subnet_network_security_group_association" "private_endpoints" {
  subnet_id                 = azurerm_subnet.private_endpoints.id
  network_security_group_id = azurerm_network_security_group.private_endpoints.id
}