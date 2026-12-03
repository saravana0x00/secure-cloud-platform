# Control equivalence: AWS and Azure

The same security goals, expressed in each cloud. The two modules have different levels of evidence:

- **AWS** (`terraform/aws-landing-zone`): applied and destroyed against LocalStack in CI, scanned with Checkov.
- **Azure** (`terraform/azure-baseline`): validated with `terraform validate` and scanned with Checkov. **Never applied**, because there is no free emulator and no real subscription is used.

| Security goal | AWS implementation | Azure implementation | Difference or gap |
|---|---|---|---|
| Encrypt data at rest with a key you control | KMS key with rotation and an explicit key policy; S3 server-side encryption with that key | Key Vault key (RSA-HSM, wrap and unwrap only, purge protection) linked to the storage account | Azure key has an expiry date but no rotation policy yet |
| Keep data off the public internet | S3 public access block, all four settings | No public blob access, public network access off, default-deny network rules | Different controls, same outcome |
| Reach data only over a private path | VPC with an emptied default security group | Private endpoints for blob storage and the vault, in a subnet whose network security group allows only HTTPS from the virtual network and denies all other inbound traffic | AWS has no S3 VPC endpoint yet; Azure has no private DNS zone, so the private endpoints are incomplete |
| Recover from deletion or overwrite | S3 versioning and lifecycle rules | Blob versioning and 30-day delete retention for blobs and containers | Comparable |
| Know who accessed the data | S3 server access logs to a separate, encrypted, versioned log bucket | Queue service request logging with 365-day retention | **Azure gap:** no diagnostic settings sending blob access logs to a log workspace |
| See network traffic | VPC flow logs to an encrypted log group, 365-day retention | Not built | **Azure gap:** no network flow logs |
| Least-privilege identities | Scoped IAM role for flow log delivery | User-assigned identity limited to the wrap and unwrap role; shared key access disabled | Comparable |
| Short-lived access | Not applicable to this baseline | Shared access signatures expire within one day | Azure only |
| Organization-wide guardrails | Not built (no service control policies) | Not built (no Azure Policy) | **Gap in both** |

## Testing differences

| | AWS | Azure |
|---|---|---|
| Scanned with Checkov in CI | Yes | Yes, with one documented skip (queue logging is configured in a separate resource the scanner does not recognise) |
| Validated with Terraform in CI | Yes, through the apply | Yes, `validate` only |
| Applied in CI | Yes, against LocalStack | No |
| Behaviour checked after a provider upgrade | Yes, applied and destroyed | Syntax and schema only |

## Known limitations

- Provider upgrades are weaker on the Azure side: a pull request can pass validation and still fail on a real subscription.
- The Azure storage account still uses the deprecated `public_network_access_enabled` argument, which is scheduled for removal in a later provider version.
- The customer-managed key is tied to a specific key version, so rotating the key needs a Terraform change.