mock_provider "oci" {
  mock_data "oci_core_services" {
    defaults = {
      services = [{
        id         = "ocid1.service.oc1.ap-mumbai-1.tftestplaceholder"
        name       = "All ap-mumbai-1 Services In Oracle Services Network"
        cidr_block = "all-ap-mumbai-1-services-in-oracle-services-network"
      }]
    }
  }
}

variables {
  tenancy_ocid     = "ocid1.tenancy.oc1..tftestplaceholder"
  compartment_ocid = "ocid1.compartment.oc1..tftestplaceholder"
  vcn_id           = "ocid1.vcn.oc1.ap-mumbai-1.tftestplaceholder"
  drg_id           = "ocid1.drg.oc1.ap-mumbai-1.tftestplaceholder"
}

run "service_traffic_never_touches_the_internet" {
  command = apply

  assert {
    condition     = output.egress_surface.route_count == 2
    error_message = "Expected exactly two route rules: Oracle services and the private CIDR."
  }

  assert {
    condition     = output.egress_surface.no_default_route
    error_message = "No route rule may point at 0.0.0.0/0."
  }

  assert {
    condition     = output.egress_surface.service_gateway_used
    error_message = "Oracle service traffic must leave through the service gateway."
  }

  assert {
    condition     = contains(output.egress_surface.destination_types, "SERVICE_CIDR_BLOCK")
    error_message = "One route must be a SERVICE_CIDR_BLOCK route."
  }

  assert {
    condition     = output.egress_surface.services_attached >= 1
    error_message = "The service gateway must have at least one service attached."
  }

  assert {
    condition     = output.egress_surface.rule_direction == "EGRESS"
    error_message = "The security rule must be an egress rule."
  }

  assert {
    condition     = output.egress_surface.rule_port == 443
    error_message = "The egress rule should allow HTTPS only."
  }
}
