module "egress" {
  source = "../../modules/egress"

  compartment_ocid = var.compartment_ocid
  vcn_id           = var.vcn_id
  drg_id           = var.drg_id
}
