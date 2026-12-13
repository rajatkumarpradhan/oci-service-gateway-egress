# oci-service-gateway-egress

A VCN egress design for Oracle Cloud Infrastructure where Oracle service
traffic leaves through a **service gateway** and private traffic leaves through
a **DRG**, with no internet gateway and no NAT gateway in the path. Includes a
Terraform module, a `terraform test` suite that asserts the egress shape, and a
small Python auditor that fails a review when a route table or security rule
opens more egress than the design allows.

## What is in here

```
egress/audit.py                       egress design auditor (stdlib only)
egress/sample_egress.json             simulated sample document
tests/test_audit.py                   18 unittest cases for the auditor
terraform/modules/egress/             service gateway + route table + NSG + rule
terraform/environments/dev/           dev wiring, providers, tfvars example
terraform/environments/dev/tests/     terraform test asserting the egress shape
docs/egress-model.md                  the two-path egress model and its reasoning
.github/workflows/ci.yml              CI: terraform + python 3.10/3.11/3.12
```

## The design

- `oci_core_service_gateway` attached to the VCN with the "All Services In
  Oracle Services Network" service, so Object Storage and OCIR traffic never
  reaches the internet.
- `oci_core_route_table` with exactly two rules: a `SERVICE_CIDR_BLOCK` rule
  pointing at the service gateway, and a `CIDR_BLOCK` rule for the private
  range pointing at the DRG.
- `oci_core_network_security_group` with one egress rule: TCP 443 to the
  private CIDR only. No `0.0.0.0/0`, no allow-all protocol.

`terraform test` asserts all of that against a mocked provider, so a future
edit that adds a default route or widens the rule fails CI instead of quietly
shipping.

## Running it

Python auditor (no dependencies, Python 3.10+):

```bash
python3 -m unittest discover -s tests -v
python3 egress/audit.py < egress/sample_egress.json
```

Terraform (1.6+ for `terraform test`, provider `oracle/oci`):

```bash
cd terraform/environments/dev
terraform init -backend=false
terraform validate
terraform test
```

To plan against a real tenancy, copy `terraform.tfvars.example` to
`terraform.tfvars`, fill in your own OCIDs, and set credentials through the
provider's normal environment variables. `terraform.tfvars` is gitignored.

## Auditor checks

Given a JSON document describing `service_traffic`, `route_rules` and
`egress_rules`, the auditor reports:

- Oracle service traffic in use but no `SERVICE_CIDR_BLOCK` route.
- A route rule to `0.0.0.0/0` (default route through any gateway).
- Missing or malformed `destination`, `destination_type`, `network_entity`.
- An egress rule allowing every protocol, missing explicit ports, pointing at
  the whole internet, or opening SSH/RDP/MySQL/Postgres ports.

## Deployment status

**Not deployed.** Nothing in this repository has been applied to a real
tenancy. The Terraform is validated (`terraform validate`) and its behaviour is
asserted with a mocked provider (`terraform test`); the Python auditor and its
tests run locally and in CI. No OCI resource was created, no tenancy
credentials are included, and no output in this repository is an export from a
live tenancy. `egress/sample_egress.json` is a hand-written, simulated
document, labelled as such in the file.

## Tests

- Python: 18 unittest cases covering valid and invalid route tables and
  security rules, plus malformed input handling.
- Terraform: 1 `terraform test` run with 7 assertions on the mocked plan
  (route count, no default route, service gateway used, service CIDR route
  present, services attached, egress direction, HTTPS-only port).

## License

MIT
