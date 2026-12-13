variable "compartment_ocid" {
  type = string
}

variable "vcn_id" {
  type = string
}

variable "drg_id" {
  type        = string
  description = "DRG the private CIDR route points at."
}

variable "private_cidr" {
  type    = string
  default = "10.0.0.0/16"
}
