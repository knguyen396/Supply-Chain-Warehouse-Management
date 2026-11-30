import json
import os
import unittest
from http.cookiejar import CookieJar
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPCookieProcessor, Request, build_opener
from uuid import uuid4

BASE = os.getenv("G3_TEST_URL", "http://127.0.0.1:8000").rstrip("/")


def request(path, method="GET", body=None, client=None, include_header=True):
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Content-Type": "application/json"}
    if include_header:
        headers["X-G3-Request"] = "1"
    req = Request(BASE + path, data=data, method=method, headers=headers)
    try:
        response = (client or build_opener()).open(req, timeout=10)
    except HTTPError as error:
        response = error
    with response:
        raw = response.read()
        if raw and "application/json" in response.headers.get("Content-Type", ""):
            return response.status, json.loads(raw)
        return response.status, raw


@unittest.skipUnless(os.getenv("G3_INTEGRATION_TEST_WRITES") == "1", "Opt in to writes on a disposable local database.")
class WarehouseIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if urlsplit(BASE).hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise ValueError("Integration tests require a local app backed by a disposable database.")

    def setUp(self):
        self.client = build_opener(HTTPCookieProcessor(CookieJar()))
        self.suffix = uuid4().hex[:12]
        self.admin_credentials = {"username": "qa_admin_" + self.suffix, "password": "QaAdmin1!"}
        self.workspace_name = "Integration QA " + self.suffix
        registration = {**self.admin_credentials, "workspace_name": self.workspace_name}
        admin = self.call("/api/auth/register", "POST", registration, 201)
        self.assertEqual(admin["role"], "admin")
        self.assertEqual(self.call("/api/warehouses"), [])
        self.call("/api/auth/logout", "POST", expected=204)
        self.assertEqual(self.call("/api/auth/login", "POST", self.admin_credentials)["workspace_id"], admin["workspace_id"])
        for code in ("W001", "W002"):
            self.call("/api/warehouses", "POST",
                      {"warehouse_id": code, "warehouse_name": code, "location_address": "Test address", "capacity": 100}, 201)
        for code in ("P001", "P002", "P003"):
            self.call("/api/products", "POST",
                      {"product_id": code, "product_name": code, "unit": "cái", "min_reorder_level": 20, "unit_price": "15.25"}, 201)
        for warehouse, product, quantity in (("W001", "P002", 55), ("W002", "P002", 40), ("W001", "P003", 30)):
            self.call(f"/api/inventory/{warehouse}/{product}", "PUT", {"quantity_on_hand": quantity})
        self.call("/api/suppliers", "POST", {"supplier_id": "S001", "supplier_name": "Test supplier",
                                            "contact_email": "sales@example.com", "phone_number": "0901234567",
                                            "address": "12 Nguyễn Huệ"}, 201)

    def call(self, path, method="GET", body=None, expected=200):
        status, result = request(path, method, body, self.client)
        self.assertEqual(status, expected, result)
        return result

    def test_authentication_and_roles(self):
        self.assertEqual(request("/api/dashboard")[0], 401)
        self.assertEqual(request("/api/auth/login", "POST", {}, include_header=False)[0], 422)
        self.assertEqual(request("/api/auth/logout", "POST", client=self.client, include_header=False)[0], 403)
        self.call("/api/shipments", "POST", self.shipment("TSROLE"), 201)
        shipment = "/api/shipments/TSROLE"
        self.call(shipment + "/lines/P002", "PUT", {"shipped_quantity": 1})
        users = {}
        for role in ("warehouse", "procurement", "logistics"):
            credentials = {"username": f"qa_{role}_{self.suffix}", "password": "QaStaff2!"}
            self.call("/api/users", "POST", {**credentials, "role": role}, 201)
            client = build_opener(HTTPCookieProcessor(CookieJar()))
            status, user = request("/api/auth/login", "POST", credentials, client)
            self.assertEqual((status, user["role"]), (200, role))
            self.assertEqual(request("/api/inventory", client=client)[0], 200)
            self.assertEqual(request("/api/users", client=client)[0], 403)
            users[role] = (client, user)
        procurement, user = users["procurement"]
        warehouse, _ = users["warehouse"]
        logistics, _ = users["logistics"]
        self.assertEqual(request(shipment + "/status", "PATCH", {"status": "In-Transit"}, procurement)[0], 403)
        self.assertEqual(self.call(shipment)["item"]["status"], "Pending")
        self.assertEqual(request("/api/orders", client=warehouse)[0], 403)
        self.assertEqual(request("/api/alerts", client=warehouse)[0], 200)
        self.assertEqual(request(shipment + "/status", "PATCH", {"status": "In-Transit"}, logistics, False)[0], 403)
        self.assertEqual(request(shipment + "/status", "PATCH", {"status": "In-Transit"}, logistics)[0], 200)
        self.call(f"/api/users/{user['user_id']}/role", "PATCH", {"role": "warehouse"})
        self.assertEqual(request("/api/orders", client=procurement)[0], 401)
        self.assertEqual(request("/api/auth/logout", "POST", client=logistics)[0], 204)
        self.assertEqual(request("/api/shipments", client=logistics)[0], 401)

    def test_account_creation_rules(self):
        credentials = {"username": "qa_staff_" + self.suffix, "password": "QaStaff2!", "role": "warehouse"}
        self.call("/api/users", "POST", {**credentials, "password": "onlylowercase"}, 422)
        self.call("/api/users", "POST", credentials, 201)
        conflict = self.call("/api/users", "POST", {**credentials, "username": credentials["username"].upper()}, 409)
        self.assertEqual(conflict["detail"], "Tên đăng nhập đã được sử dụng.")

    def stock(self, warehouse, product):
        items = self.call("/api/inventory?warehouse_id=" + warehouse)
        return next(item["quantity_on_hand"] for item in items if item["product_id"] == product)

    def test_pages_and_catalogs(self):
        self.assertIn(b'id="screen"', self.call("/"))
        self.assertIn(b"async function render", self.call("/assets/app.js"))
        spec = self.call("/openapi.json")
        self.assertIn("/api/shipments/{record_id}/status", spec["paths"])
        metrics = self.call("/api/dashboard")["metrics"]
        self.assertEqual(metrics["warehouses"], 2)
        for route in ("warehouses", "products", "inventory", "suppliers"):
            self.assertTrue(self.call("/api/" + route))
        for route in ("orders", "shipments", "alerts"):
            self.assertEqual(self.call("/api/" + route), [])
        self.assertEqual(self.call("/api/products/P001/bom"), [])
        product = {"product_id": "p001", "product_name": "Duplicate", "unit": "cái",
                   "min_reorder_level": 20, "unit_price": "15.25"}
        self.call("/api/products", "POST", product, 409)
        self.call("/api/warehouses/W001", "DELETE", expected=409)
        self.call("/api/inventory/W001/P002", "PUT", {"quantity_on_hand": -1}, expected=422)
        self.call("/api/inventory/W001/P002", "PUT", {"quantity_on_hand": 15})
        alert = next(a for a in self.call("/api/alerts") if a["warehouse_id"] == "W001" and a["product_id"] == "P002" and a["status"] == "Pending")
        self.call("/api/alerts/" + alert["alert_id"] + "/resolve", "PATCH", expected=404)
        self.call("/api/inventory/W001/P002", "PUT", {"quantity_on_hand": 55})
        self.assertEqual(next(a for a in self.call("/api/alerts") if a["alert_id"] == alert["alert_id"])["status"], "Resolved")

        warehouse = {"warehouse_id": "tw001", "warehouse_name": "Test warehouse", "location_address": "Test address", "capacity": 5}
        created = self.call("/api/warehouses", "POST", warehouse, 201)
        self.assertEqual(created["warehouse_id"], "TW001")
        self.call("/api/warehouses", "POST", warehouse, 409)
        warehouse["warehouse_id"] = "TW001"
        warehouse["capacity"] = 8
        self.call("/api/warehouses/TW001", "PUT", warehouse)
        updated = next(row for row in self.call("/api/warehouses") if row["warehouse_id"] == "TW001")
        self.assertEqual(updated["capacity"], 8)
        self.call("/api/warehouses/TW001", "DELETE", expected=204)

    def test_supplier_contact_validation(self):
        base = "/api/suppliers"
        supplier = {"supplier_id": "S002", "supplier_name": "Contact QA",
                    "contact_email": " sales@example.com ", "phone_number": "+84 901-234-567",
                    "address": " 12/3 Nguyễn Huệ, TP.HCM "}
        checks = {"contact_email": ("sales @example.com", "sales@example"),
                  "phone_number": ("090123456", "0123456789012345", "09abc34567", "84+901234567"),
                  "address": ()}
        labels = {"contact_email": "Email", "phone_number": "Số điện thoại", "address": "Địa chỉ"}
        for method, path in (("POST", base), ("PUT", base + "/S002")):
            for field, invalid in checks.items():
                for value in (None, "", "   ", *invalid):
                    with self.subTest(method=method, field=field, value=value):
                        response = self.call(path, method, {**supplier, field: value}, 422)
                        self.assertIn(labels[field], response["detail"])
                missing = {key: value for key, value in supplier.items() if key != field}
                self.assertIn(labels[field], self.call(path, method, missing, 422)["detail"])
            response = self.call(path, method, supplier, 201 if method == "POST" else 200)
            self.assertEqual(response["contact_email"], "sales@example.com")
            self.assertEqual(response["phone_number"], "+84901234567")
            self.assertEqual(response["address"], "12/3 Nguyễn Huệ, TP.HCM")

    def test_order_quantity_limits(self):
        self.call("/api/orders", "POST",
                  {"order_id": "TOLIMIT", "supplier_id": "S001", "order_date": "2026-11-26"}, 201)
        base = "/api/orders/TOLIMIT"
        line = base + "/lines/P002"
        for quantity in (1, 10_000):
            self.call(line, "PUT", {"order_quantity": quantity, "unit_price": "1.00"})
        for quantity in (-1, 0, 10_001, 1.5, "2", True):
            with self.subTest(quantity=quantity):
                response = self.call(line, "PUT", {"order_quantity": quantity, "unit_price": "1.00"}, 422)
                self.assertIn("1 đến 10.000", response["detail"])
        self.assertEqual(self.call(base)["item"]["total_order_value"], 10_000)
        self.call("/api/shipments", "POST", self.shipment("TSLIMIT"), 201)
        self.call("/api/shipments/TSLIMIT/lines/P002", "PUT", {"shipped_quantity": 10_001})

    def test_other_quantity_limits(self):
        self.call("/api/shipments", "POST", self.shipment("TSLIMIT"), 201)
        self.call("/api/inventory/W001/P003", "PUT", {"quantity_on_hand": 0})
        cases = (
            ("PUT", "/api/warehouses/W001", "capacity",
             {"warehouse_id": "W001", "warehouse_name": "W001", "location_address": "Test address"}),
            ("PUT", "/api/products/P001", "min_reorder_level",
             {"product_id": "P001", "product_name": "P001", "unit": "cái", "unit_price": "15.25"}),
            ("PUT", "/api/inventory/W001/P002", "quantity_on_hand", {}),
            ("PUT", "/api/shipments/TSLIMIT/lines/P002", "shipped_quantity", {}),
        )
        for method, path, field, body in cases:
            with self.subTest(field=field):
                self.call(path, method, {**body, field: 100_000})
                error = self.call(path, method, {**body, field: 100_001}, 422)
                self.assertIn("100.000", error["detail"])

    def test_order_totals(self):
        order = {"order_id": "TO001", "supplier_id": "S001", "order_date": "2026-11-26"}
        self.call("/api/orders", "POST", order, 201)
        base = "/api/orders/TO001"
        self.call(base + "/status", "PATCH", {"status": "Completed"}, 409)
        self.call(base + "/lines/P002", "PUT", {"order_quantity": 2, "unit_price": "15.25"})
        self.assertEqual(self.call(base)["item"]["total_order_value"], 30.5)
        self.call(base + "/lines/P002", "PUT", {"order_quantity": 3, "unit_price": "15.25"})
        self.call(base + "/lines/P003", "PUT", {"order_quantity": 1, "unit_price": "9.00"})
        self.call(base + "/lines/P003", "DELETE", expected=204)
        self.assertEqual(self.call(base)["item"]["total_order_value"], 45.75)
        self.call(base + "/status", "PATCH", {"status": "Completed"})

    def shipment(self, code):
        return {"shipment_id": code, "tracking_number": "TEST-" + code, "source_warehouse_id": "W001",
                "dest_warehouse_id": "W002", "dispatch_date": "2026-11-26T09:00",
                "estimated_arrival": "2026-11-26T12:00"}

    def test_warehouse_capacity(self):
        self.call("/api/inventory/W001/P002", "PUT", {"quantity_on_hand": 70})
        self.call("/api/inventory/W001/P002", "PUT", {"quantity_on_hand": 71}, expected=409)
        self.assertEqual(self.stock("W001", "P002"), 70)
        warehouse = next(w for w in self.call("/api/warehouses") if w["warehouse_id"] == "W001")
        self.call("/api/warehouses/W001", "PUT", {**warehouse, "capacity": 99}, expected=409)

        self.call("/api/inventory/W002/P003", "PUT", {"quantity_on_hand": 60})
        self.call("/api/shipments", "POST", self.shipment("CAP01"), 201)
        base = "/api/shipments/CAP01"
        self.call(base + "/lines/P002", "PUT", {"shipped_quantity": 1})
        self.call(base + "/status", "PATCH", {"status": "In-Transit"})
        response = self.call(base + "/status", "PATCH", {"status": "Completed"}, 409)
        self.assertIn("sức chứa", response["detail"])
        self.assertEqual(self.call(base)["item"]["status"], "In-Transit")
        self.assertEqual(self.stock("W001", "P002"), 70)
        self.assertEqual(self.stock("W002", "P002"), 40)

    def test_shipment_and_rollback(self):
        shipment = self.shipment("TS001")
        first_source, first_dest = self.stock("W001", "P002"), self.stock("W002", "P002")
        self.call("/api/shipments", "POST", shipment, 201)
        base = "/api/shipments/TS001"
        self.call(base + "/status", "PATCH", {"status": "In-Transit"}, 409)
        self.call(base + "/lines/P002", "PUT", {"shipped_quantity": 3})
        self.call(base + "/status", "PATCH", {"status": "In-Transit"})
        self.call(base + "/lines/P002", "DELETE", expected=409)
        self.call(base + "/status", "PATCH", {"status": "Completed"})
        self.assertEqual(self.stock("W001", "P002"), first_source - 3)
        self.assertEqual(self.stock("W002", "P002"), first_dest + 3)
        self.call(base + "/status", "PATCH", {"status": "Completed"})
        self.assertEqual(self.stock("W001", "P002"), first_source - 3)

        shipment.update(shipment_id="TS002", tracking_number="TEST-TS002")
        self.call("/api/shipments", "POST", shipment, 201)
        base = "/api/shipments/TS002"
        self.call(base + "/lines/P002", "PUT", {"shipped_quantity": 1})
        self.call(base + "/lines/P003", "PUT", {"shipped_quantity": self.stock("W001", "P003") + 1})
        self.call(base + "/status", "PATCH", {"status": "In-Transit"})
        self.call(base + "/status", "PATCH", {"status": "Completed"}, 409)
        self.assertEqual(self.call(base)["item"]["status"], "In-Transit")
        self.assertEqual(self.stock("W001", "P002"), first_source - 3)
        self.assertEqual(self.stock("W002", "P002"), first_dest + 3)
