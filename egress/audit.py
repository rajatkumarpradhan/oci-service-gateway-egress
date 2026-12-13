"""VCN egress path auditor (dependency-free).

Checks a VCN's outbound design before it is applied: service traffic should
leave through a service gateway, not the internet; default routes should not
send everything to 0.0.0.0/0; and security group egress rules should name a
port and a destination rather than allow-all.

Offline checks only; it does not call OCI.

Input shape:

  {"service_traffic": ["objectstorage", "ocir"],
   "route_rules": [{"destination": "all-services-in-oracle-services-network",
                    "destination_type": "SERVICE_CIDR_BLOCK",
                    "network_entity": "service-gateway"}],
   "egress_rules": [{"destination": "10.0.0.0/16", "protocol": "6",
                     "port_min": 443, "port_max": 443}]}

NOTE: the bundled sample is simulated, hand-written data, not an OCI export.
"""

import json
import re
import sys

DEFAULT_ROUTE = "0.0.0.0/0"
SENSITIVE_PORTS = (22, 3389, 3306, 5432)
CIDR_RE = re.compile(r"^\d{1,3}(\.\d{1,3}){3}/\d{1,2}$")


def validate_service_routing(service_traffic, route_rules):
    """Oracle service traffic needs a service-gateway route."""
    if not service_traffic:
        return []
    if not isinstance(route_rules, list):
        return ["route_rules must be a JSON array"]
    has_service_route = any(
        isinstance(rule, dict) and rule.get("destination_type") == "SERVICE_CIDR_BLOCK"
        for rule in route_rules
    )
    if not has_service_route:
        return ["service traffic is used but no SERVICE_CIDR_BLOCK route exists: it will leave through the internet"]
    return []


def validate_route_rules(route_rules):
    """Return problems with the route rules."""
    if not isinstance(route_rules, list) or not route_rules:
        return ["route_rules must be a non-empty JSON array"]
    problems = []
    for rule in route_rules:
        if not isinstance(rule, dict):
            problems.append("every route rule must be a JSON object")
            continue
        destination = rule.get("destination")
        destination_type = rule.get("destination_type")
        entity = rule.get("network_entity")
        if not isinstance(destination, str) or not destination.strip():
            problems.append("route rule is missing a destination")
        if destination_type not in ("CIDR_BLOCK", "SERVICE_CIDR_BLOCK"):
            problems.append("route rule destination_type %r must be CIDR_BLOCK or SERVICE_CIDR_BLOCK" % (destination_type,))
        if not isinstance(entity, str) or not entity.strip():
            problems.append("route rule is missing a network_entity")
        if destination == DEFAULT_ROUTE and destination_type == "CIDR_BLOCK":
            problems.append(
                "default route to 0.0.0.0/0 via %r: every unmatched flow leaves through that gateway" % (entity,)
            )
        elif isinstance(destination, str) and CIDR_RE.match(destination) and destination != DEFAULT_ROUTE:
            pass
        elif destination_type == "CIDR_BLOCK" and isinstance(destination, str) and not CIDR_RE.match(destination):
            problems.append("route destination %r is not a CIDR" % destination)
    return problems


def validate_egress_rules(egress_rules):
    """Return problems with the security group egress rules."""
    if not isinstance(egress_rules, list) or not egress_rules:
        return ["egress_rules must be a non-empty JSON array"]
    problems = []
    for rule in egress_rules:
        if not isinstance(rule, dict):
            problems.append("every egress rule must be a JSON object")
            continue
        destination = rule.get("destination")
        protocol = rule.get("protocol")
        label = destination or "<no destination>"
        if not isinstance(destination, str) or not CIDR_RE.match(destination):
            problems.append("egress rule %r needs a CIDR destination" % (label,))
        if protocol == "all":
            problems.append("egress rule to %r allows every protocol" % (label,))
        elif protocol not in ("6", "17", "1"):
            problems.append("egress rule to %r has an unexpected protocol %r" % (label, protocol))
        port_min = rule.get("port_min")
        port_max = rule.get("port_max")
        if protocol in ("6", "17"):
            if not isinstance(port_min, int) or not isinstance(port_max, int):
                problems.append("egress rule to %r needs explicit port_min and port_max" % (label,))
            elif port_min > port_max:
                problems.append("egress rule to %r has port_min above port_max" % (label,))
            elif destination == DEFAULT_ROUTE:
                problems.append(
                    "egress rule to the whole internet on ports %d-%d: scope it to the service CIDR"
                    % (port_min, port_max)
                )
            elif any(port_min <= port <= port_max for port in SENSITIVE_PORTS):
                problems.append(
                    "egress rule to %r opens management or database port(s) in %d-%d"
                    % (label, port_min, port_max)
                )
    return problems


def audit_document(doc):
    """Audit a parsed egress document and return a list of findings."""
    findings = []
    route_rules = doc.get("route_rules", [])
    findings.extend(validate_service_routing(doc.get("service_traffic", []), route_rules))
    findings.extend(validate_route_rules(route_rules))
    findings.extend(validate_egress_rules(doc.get("egress_rules", [])))
    return findings


def handle(raw):
    """Entry point: raw JSON document -> result dict."""
    try:
        doc = json.loads(raw)
    except (TypeError, ValueError):
        return {"ok": False, "error": "invalid JSON"}
    if not isinstance(doc, dict):
        return {"ok": False, "error": "document must be a JSON object"}
    findings = audit_document(doc)
    return {"ok": True, "verdict": "pass" if not findings else "fail", "findings": findings}


if __name__ == "__main__":
    print(json.dumps(handle(sys.stdin.read()), indent=2, sort_keys=True))
