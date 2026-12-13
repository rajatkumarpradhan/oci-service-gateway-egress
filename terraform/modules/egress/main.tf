data "oci_core_services" "all" {
  filter {
    name   = "name"
    values = ["All .* Services In Oracle Services Network"]
  }
}

resource "oci_core_service_gateway" "this" {
  compartment_id = var.compartment_ocid
  vcn_id         = var.vcn_id
  display_name   = "oracle-services-gateway"

  services {
    service_id = data.oci_core_services.all.services[0].id
  }

  freeform_tags = {
    project = "oci-service-gateway-egress"
  }
}

resource "oci_core_route_table" "private" {
  compartment_id = var.compartment_ocid
  vcn_id         = var.vcn_id
  display_name   = "private-egress"

  route_rules {
    destination       = "all-services-in-oracle-services-network"
    destination_type  = "SERVICE_CIDR_BLOCK"
    network_entity_id = oci_core_service_gateway.this.id
  }

  route_rules {
    destination       = var.private_cidr
    destination_type  = "CIDR_BLOCK"
    network_entity_id = var.drg_id
  }

  freeform_tags = {
    project = "oci-service-gateway-egress"
  }
}

resource "oci_core_network_security_group" "app" {
  compartment_id = var.compartment_ocid
  vcn_id         = var.vcn_id
  display_name   = "app-egress"

  freeform_tags = {
    project = "oci-service-gateway-egress"
  }
}

resource "oci_core_network_security_group_security_rule" "https_to_private" {
  network_security_group_id = oci_core_network_security_group.app.id
  direction                 = "EGRESS"
  protocol                  = "6"
  destination               = var.private_cidr
  destination_type          = "CIDR_BLOCK"
  description               = "HTTPS to the private network only"

  tcp_options {
    destination_port_range {
      min = 443
      max = 443
    }
  }
}
