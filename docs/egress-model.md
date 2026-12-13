# Egress model

The VCN in this project has no internet gateway and no NAT gateway. Outbound
traffic has exactly two legal paths:

| Traffic | Path | Why |
| --- | --- | --- |
| Oracle services (Object Storage, OCIR, monitoring) | service gateway | Stays inside the Oracle network; no internet exposure and no NAT cost. |
| Other private networks (on-prem, other VCNs) | DRG route | Private peering over the DRG. |

Anything else is dropped by design. If a workload later needs the public
internet, that is a deliberate change: add a NAT gateway and a route rule for
that specific destination, and let `egress/audit.py` show the new rule in the
review.

## Why the auditor exists

Terraform validates types, not intent. A route table with a `0.0.0.0/0` rule
is valid Terraform and a bad egress design. `egress/audit.py` checks the
intent: service traffic has a service-gateway route, no route sends everything
to the internet, and every security group egress rule names a destination and
an explicit port.
