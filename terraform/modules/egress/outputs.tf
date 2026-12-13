output "service_gateway_id" {
  value = oci_core_service_gateway.this.id
}

output "route_table_id" {
  value = oci_core_route_table.private.id
}

output "nsg_id" {
  value = oci_core_network_security_group.app.id
}

output "test_surface" {
  value = {
    route_count          = length(oci_core_route_table.private.route_rules)
    destinations         = [for r in oci_core_route_table.private.route_rules : r.destination]
    destination_types    = [for r in oci_core_route_table.private.route_rules : r.destination_type]
    service_gateway_used = anytrue([for r in oci_core_route_table.private.route_rules : r.network_entity_id == oci_core_service_gateway.this.id])
    no_default_route     = alltrue([for r in oci_core_route_table.private.route_rules : r.destination != "0.0.0.0/0"])
    services_attached    = length(oci_core_service_gateway.this.services)
    rule_direction       = oci_core_network_security_group_security_rule.https_to_private.direction
    rule_port            = oci_core_network_security_group_security_rule.https_to_private.tcp_options[0].destination_port_range[0].min
  }
}
