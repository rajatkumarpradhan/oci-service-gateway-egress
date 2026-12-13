output "service_gateway_id" {
  value = module.egress.service_gateway_id
}

output "route_table_id" {
  value = module.egress.route_table_id
}

output "egress_surface" {
  value = module.egress.test_surface
}
