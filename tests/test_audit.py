import json
import unittest

from egress import audit

GOOD = {
    "service_traffic": ["objectstorage"],
    "route_rules": [
        {"destination": "all-services-in-oracle-services-network",
         "destination_type": "SERVICE_CIDR_BLOCK", "network_entity": "service-gateway"},
        {"destination": "10.0.0.0/16", "destination_type": "CIDR_BLOCK", "network_entity": "drg"},
    ],
    "egress_rules": [
        {"destination": "10.0.0.0/16", "protocol": "6", "port_min": 443, "port_max": 443},
    ],
}


def good():
    return json.loads(json.dumps(GOOD))


class TestHandle(unittest.TestCase):
    def test_invalid_json(self):
        self.assertEqual(audit.handle("{")["error"], "invalid JSON")

    def test_non_object(self):
        self.assertEqual(audit.handle("[]")["error"], "document must be a JSON object")

    def test_good_passes(self):
        out = audit.handle(json.dumps(GOOD))
        self.assertEqual(out["verdict"], "pass")
        self.assertEqual(out["findings"], [])


class TestServiceRouting(unittest.TestCase):
    def test_service_traffic_without_service_route(self):
        doc = good()
        doc["route_rules"] = [doc["route_rules"][1]]
        self.assertTrue(any("leave through the internet" in f for f in audit.audit_document(doc)))

    def test_no_service_traffic_needs_no_service_route(self):
        doc = good()
        doc["service_traffic"] = []
        doc["route_rules"] = [doc["route_rules"][1]]
        self.assertEqual(audit.audit_document(doc), [])


class TestRouteRules(unittest.TestCase):
    def test_empty_routes(self):
        doc = good()
        doc["route_rules"] = []
        self.assertIn("route_rules must be a non-empty JSON array", audit.audit_document(doc))

    def test_default_route_is_flagged(self):
        doc = good()
        doc["route_rules"].append(
            {"destination": "0.0.0.0/0", "destination_type": "CIDR_BLOCK", "network_entity": "internet-gateway"}
        )
        self.assertTrue(any("every unmatched flow" in f for f in audit.audit_document(doc)))

    def test_bad_destination_type(self):
        doc = good()
        doc["route_rules"][1]["destination_type"] = "ANY"
        self.assertTrue(any("destination_type" in f for f in audit.audit_document(doc)))

    def test_missing_network_entity(self):
        doc = good()
        del doc["route_rules"][1]["network_entity"]
        self.assertTrue(any("network_entity" in f for f in audit.audit_document(doc)))

    def test_non_cidr_destination(self):
        doc = good()
        doc["route_rules"][1]["destination"] = "somewhere"
        self.assertTrue(any("is not a CIDR" in f for f in audit.audit_document(doc)))


class TestEgressRules(unittest.TestCase):
    def test_empty_rules(self):
        doc = good()
        doc["egress_rules"] = []
        self.assertIn("egress_rules must be a non-empty JSON array", audit.audit_document(doc))

    def test_all_protocols(self):
        doc = good()
        doc["egress_rules"][0]["protocol"] = "all"
        self.assertTrue(any("every protocol" in f for f in audit.audit_document(doc)))

    def test_internet_egress(self):
        doc = good()
        doc["egress_rules"][0] = {"destination": "0.0.0.0/0", "protocol": "6", "port_min": 443, "port_max": 443}
        self.assertTrue(any("whole internet" in f for f in audit.audit_document(doc)))

    def test_sensitive_port(self):
        doc = good()
        doc["egress_rules"][0] = {"destination": "10.0.0.0/16", "protocol": "6", "port_min": 22, "port_max": 22}
        self.assertTrue(any("management or database port" in f for f in audit.audit_document(doc)))

    def test_port_range_inverted(self):
        doc = good()
        doc["egress_rules"][0]["port_min"] = 500
        doc["egress_rules"][0]["port_max"] = 400
        self.assertTrue(any("port_min above port_max" in f for f in audit.audit_document(doc)))

    def test_missing_ports(self):
        doc = good()
        del doc["egress_rules"][0]["port_min"]
        self.assertTrue(any("explicit port_min" in f for f in audit.audit_document(doc)))

    def test_bad_destination(self):
        doc = good()
        doc["egress_rules"][0]["destination"] = "the-internet"
        self.assertTrue(any("needs a CIDR destination" in f for f in audit.audit_document(doc)))

    def test_unexpected_protocol(self):
        doc = good()
        doc["egress_rules"][0]["protocol"] = "47"
        self.assertTrue(any("unexpected protocol" in f for f in audit.audit_document(doc)))


if __name__ == "__main__":
    unittest.main()
