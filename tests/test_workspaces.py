import json
import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from http.cookiejar import CookieJar
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, Request, build_opener
from uuid import uuid4


def client():
    return build_opener(HTTPCookieProcessor(CookieJar()))


@unittest.skipUnless(os.getenv("G3_WORKSPACE_TEST_URL"), "Set G3_WORKSPACE_TEST_URL for a disposable schema.")
class Workspaces(unittest.TestCase):
    base = os.getenv("G3_WORKSPACE_TEST_URL")

    def call(self, browser, path, method="GET", data=None, expected=200, workspace=None, protect=True):
        headers = {"X-G3-Request": "1"} if protect else {}
        if data is not None:
            headers["Content-Type"] = "text/csv" if isinstance(data, bytes) else "application/json"
        if workspace is not None:
            headers["X-G3-Workspace"] = workspace
        body = data if data is None or isinstance(data, bytes) else json.dumps(data).encode()
        try:
            response = browser.open(Request(self.base + "/api/" + path, data=body, method=method, headers=headers), timeout=8)
        except HTTPError as exc:
            response = exc
        with response:
            raw = response.read()
            self.assertEqual(response.status, expected, raw)
            return json.loads(raw) if raw else None

    def new(self, browser):
        name = "test_" + uuid4().hex[:15]
        payload = {"username": name, "password": "Disposable-1234", "workspace_name": "Test " + name}
        return self.call(browser, "auth/register", "POST", payload, 201), payload

    def import_csv(self, browser, kind, text, commit=False, **mapping):
        query = {"commit": str(commit).lower()}
        if mapping:
            query["columns"] = json.dumps(mapping)
        return self.call(browser, "import/" + kind + "?" + urlencode(query), "POST", text.encode("utf-8"))

    def test_registration_membership_switch_and_role_scope(self):
        a, b = client(), client()
        self.call(a, "auth/register", "POST", {"username": "abc", "password": "Disposable-1234", "workspace_name": "x"}, 403, protect=False)
        ua, payload = self.new(a)
        ub, _ = self.new(b)
        self.call(client(), "auth/register", "POST", payload, 409)
        self.assertEqual(ua["role"], "admin")
        self.assertEqual(self.call(a, "warehouses"), [])
        self.call(a, "workspaces/switch", "POST", {"workspace_id": ub["workspace_id"]}, 403)
        self.call(a, "users/" + str(ub["user_id"]) + "/role", "PATCH", {"role": "warehouse"}, 404)
        other = self.call(a, "workspaces", "POST", {"name": "Second"}, 201)
        self.assertNotEqual(other["workspace_id"], ua["workspace_id"])
        self.assertEqual(len(other["workspaces"]), 2)
        self.call(a, "warehouses", workspace=ua["workspace_id"], expected=409)
        self.call(a, "workspaces/switch", "POST", {"workspace_id": ua["workspace_id"]})
        staff = {"username": "staff_" + uuid4().hex[:12], "password": "Disposable-1234", "role": "warehouse"}
        self.call(a, "users", "POST", staff, 201)
        staff.pop("role")
        team = client()
        self.assertEqual(self.call(team, "auth/login", "POST", staff)["role"], "warehouse")
        self.call(team, "import/warehouses", "POST", b"a,b\n1,2", 403)
        self.assertEqual(len(self.call(b, "users")), 1)

    def test_creation_password_rules_and_legacy_login(self):
        admin = client()
        self.new(admin)
        name = "policy_" + uuid4().hex[:12]
        for password in ("Abc12!x", "A1!" + "x" * 14, "abc1234!", "Abcdefg!", "Abc1234 ", "Abc1234é"):
            with self.subTest(password=password):
                self.call(client(), "auth/register", "POST",
                          {"username": name, "password": password, "workspace_name": "Rejected"}, 422)
                self.call(admin, "users", "POST",
                          {"username": name, "password": password, "role": "warehouse"}, 422)
        self.call(client(), "auth/register", "POST",
                  {"username": name, "password": "Abc1234!", "workspace_name": "Minimum"}, 201)
        staff = {"username": name + "_staff", "password": "A1!" + "x" * 13}
        self.call(admin, "users", "POST", {**staff, "role": "warehouse"}, 201)
        team = client()
        self.assertEqual(self.call(team, "auth/login", "POST", staff)["role"], "warehouse")
        self.call(team, "users", "POST", {**staff, "role": "admin"}, 403)
        if not os.getenv("G3_WORKSPACE_TEST_SQL"):
            return
        from backend.auth import password_hash
        from backend.database import session
        old_password = "legacy-password-longer-than-16"
        with session() as cursor:
            cursor.execute("UPDATE app_user SET password_hash = %s WHERE username = %s",
                           (password_hash(old_password), staff["username"]))
        self.call(client(), "auth/login", "POST",
                  {"username": staff["username"], "password": old_password})

    def test_username_conflicts_are_global_and_atomic(self):
        a, b = client(), client()
        _, registration = self.new(a)
        self.new(b)
        staff = {"username": "conflict_" + uuid4().hex[:12], "password": "Join123!", "role": "warehouse"}
        self.call(a, "users", "POST", staff, 201)
        duplicate = {**staff, "username": staff["username"].upper()}
        for actor in (a, b):
            conflict = self.call(actor, "users", "POST", duplicate, 409)
            self.assertEqual(conflict["detail"], "Tên đăng nhập đã được sử dụng.")
        conflict = self.call(client(), "auth/register", "POST",
                             {**registration, "username": duplicate["username"]}, 409)
        self.assertEqual(conflict["detail"], "Tên đăng nhập đã được sử dụng.")
        race_name = staff["username"] + "_race"
        def register_race():
            path = self.base + "/api/auth/register"
            payload = json.dumps({"username": race_name, "password": "Join123!", "workspace_name": race_name}).encode()
            req = Request(path, data=payload, headers={"Content-Type": "application/json", "X-G3-Request": "1"})
            try:
                with client().open(req, timeout=8) as response:
                    return response.status
            except HTTPError as exc:
                with exc:
                    return exc.code

        with ThreadPoolExecutor(max_workers=2) as pool:
            attempts = [pool.submit(register_race) for _ in range(2)]
            outcomes = [attempt.result() for attempt in attempts]
        self.assertCountEqual(outcomes, [201, 409])
        if os.getenv("G3_WORKSPACE_TEST_SQL"):
            from backend.database import session
            with session() as cursor:
                cursor.execute("SELECT COUNT(*) AS total FROM workspace WHERE name = %s", (race_name,))
                self.assertEqual(cursor.fetchone()["total"], 1)
        self.assertEqual(len(self.call(b, "users")), 1)

    def test_csv_mapping_atomic_and_reference_scope(self):
        a, b = client(), client()
        ua, _ = self.new(a)
        self.new(b)
        csv_data = "\ufeffMã kho;Tên kho;Địa chỉ;Sức chứa;Ghi chú\nw001;Kho A;Hà Nội;100;Bỏ qua\n"
        description = self.call(a, "import/warehouses/inspect", "POST", csv_data.encode())
        self.assertEqual(description["mapping"]["warehouse_id"], "Mã kho")
        self.assertEqual(self.import_csv(a, "warehouses", csv_data)["valid"], 1)
        self.assertEqual(self.call(a, "warehouses"), [])
        self.assertEqual(self.import_csv(a, "warehouses", csv_data, True)["inserted"], 1)
        self.assertEqual(self.import_csv(a, "warehouses", csv_data, True)["error_count"], 1)
        self.assertEqual(self.call(a, "warehouses")[0]["warehouse_id"], "W001")
        result = self.import_csv(a, "products", 'Code,Label,U,Price\nP001,"Bàn, dài",Cái,250000\n',
                                 True, product_id="Code", product_name="Label", unit="U", unit_price="Price")
        self.assertEqual(result["inserted"], 1)
        self.assertEqual(self.call(a, "products")[0]["min_reorder_level"], 0)
        self.assertEqual(self.import_csv(b, "inventory", "warehouse_id,product_id,quantity_on_hand\nW001,P001,15\n", True)["error_count"], 1)
        self.assertEqual(self.import_csv(a, "inventory", "warehouse_id,product_id,quantity_on_hand\nW001,P001,55\n", True)["inserted"], 1)
        for code in ("P002", "P003"):
            self.call(a, "products", "POST", {"product_id": code, "product_name": code, "unit": "piece",
                                             "min_reorder_level": 0, "unit_price": "0"}, 201)
        overflow = "warehouse_id,product_id,quantity_on_hand\nW001,P002,30\nW001,P003,16\n"
        for commit in (False, True):
            result = self.import_csv(a, "inventory", overflow, commit)
            self.assertEqual((result["valid"], result["error_count"], result["inserted"]), (1, 1, 0))
        self.assertEqual(len(self.call(a, "inventory")), 1)
        result = self.import_csv(a, "warehouses", "warehouse_id,warehouse_name,location_address,capacity\nW002,Kho B,HN,10\nW003,Kho C,HN,-5\n", True)
        self.assertEqual((result["valid"], result["error_count"], result["inserted"]), (1, 1, 0))
        self.assertEqual(len(self.call(a, "warehouses")), 1)
        dupes = "warehouse_id,warehouse_name,location_address,capacity\nW005,Kho B,HN,10\nw005,Kho C,HN,5\n"
        self.assertEqual(self.import_csv(a, "warehouses", dupes, True)["inserted"], 0)
        self.call(b, "import/warehouses?commit=true", "POST", b"workspace_id,name\n1,other\n", 422)
        self.call(b, "import/warehouses?commit=true", "POST", csv_data.encode(), 409, workspace=ua["workspace_id"])
        self.call(a, "import/warehouses/inspect", "POST", b"code,code\nA,B\n", 422)
        self.call(a, "import/warehouses/inspect", "POST", b"\xff", 422)
        self.call(a, "import/warehouses/inspect", "POST", b"x" * (1024 * 1024 + 1), 413)
        self.call(a, "import/warehouses/inspect", "POST", b"some,field\n" + b"1,2\n" * 2001, 413)

    def test_unique_warehouse_and_supplier_names(self):
        a, b = client(), client()
        self.new(a)
        self.new(b)
        warehouse = {"warehouse_id": "W1", "warehouse_name": "Kho Hà Nội", "location_address": "HN", "capacity": 10}
        supplier = {"supplier_id": "S1", "supplier_name": "Nhà cung cấp A", "contact_email": "sales@example.com",
                    "phone_number": "0901234567", "address": "12 Nguyễn Huệ"}
        for path, payload, prefix in (("warehouses", warehouse, "warehouse"), ("suppliers", supplier, "supplier")):
            id_field, name_field = prefix + "_id", prefix + "_name"
            second = {**payload, id_field: payload[id_field][0] + "2", name_field: " " + payload[name_field].upper() + " "}
            self.call(a, path, "POST", payload, 201)
            self.call(b, path, "POST", second, 201)
            self.call(a, path, "POST", second, 409)
            self.call(a, path, "POST", {**second, name_field: "Tên khác"}, 201)
            self.call(a, f"{path}/{second[id_field]}", "PUT", second, 409)
            self.call(a, f"{path}/{payload[id_field]}", "PUT", payload)

        duplicate = "warehouse_id,warehouse_name,location_address,capacity\nW3,KHO HÀ NỘI,HN,10\nW4,Kho mới,HN,10\nW5,KHO MỚI,HN,10\n"
        for commit in (False, True):
            result = self.import_csv(a, "warehouses", duplicate, commit)
            self.assertEqual((result["valid"], result["error_count"], result["inserted"]), (1, 2, 0))
        self.assertEqual(len(self.call(a, "warehouses")), 2)

    def test_add_bom_components(self):
        browser, other = client(), client()
        self.new(browser)
        self.new(other)

        def product(actor, code):
            self.call(actor, "products", "POST", {
                "product_id": code, "product_name": code, "unit": "piece",
                "min_reorder_level": 0, "unit_price": "0",
            }, 201)

        for code in ("A", "B", "C"):
            product(browser, code)
        product(other, "OTHER")

        def add(parent, child, quantity, expected):
            return self.call(browser, f"products/{parent}/bom", "POST", {
                "child_component_id": child, "quantity_required": quantity,
            }, expected)

        add("A", "B", 2, 201)
        add("B", "C", 3, 201)
        add("A", "B", 2, 409)
        add("C", "A", 1, 409)
        add("A", "a", 1, 422)
        add("A", "OTHER", 1, 404)
        for invalid in (0, 100_001, 1.5, "2", True):
            add("A", "C", invalid, 422)
        result = self.call(browser, "products/A/bom")
        self.assertEqual([(r["child_component_id"], r["depth"], int(r["total_quantity"])) for r in result],
                         [("B", 1, 2), ("C", 2, 6)])
        self.assertEqual(self.call(browser, "inventory"), [])

    def test_business_rules_do_not_cross_workspaces(self):
        a, b = client(), client()
        self.new(a)
        self.new(b)
        for account, label, quantity, price in ((a, "Alpha", 20, "10"), (b, "Beta", 40, "15")):
            for wid in ("W001", "W002"):
                self.call(account, "warehouses", "POST", {"warehouse_id": wid, "warehouse_name": label + wid, "location_address": "HN", "capacity": 100}, 201)
            self.call(account, "products", "POST", {"product_id": "P001", "product_name": label, "unit": "cái", "min_reorder_level": 10, "unit_price": price}, 201)
            self.call(account, "inventory/W001/P001", "PUT", {"quantity_on_hand": quantity})
            self.call(account, "suppliers", "POST", {"supplier_id": "S001", "supplier_name": label,
                      "contact_email": "sales@example.com", "phone_number": "0901234567", "address": "Hà Nội"}, 201)
            self.call(account, "orders", "POST", {"order_id": "O001", "supplier_id": "S001", "order_date": "2026-11-30"}, 201)
            self.call(account, "orders/O001/lines/P001", "PUT", {"order_quantity": quantity, "unit_price": price})
            self.call(account, "shipments", "POST", {"shipment_id": "SH001", "tracking_number": "same",
                      "source_warehouse_id": "W001", "dest_warehouse_id": "W002",
                      "dispatch_date": "2026-11-30T05:00:00", "estimated_arrival": "2026-11-30T07:00:00"}, 201)
        self.assertEqual(self.call(a, "orders/O001")["item"]["total_order_value"], 200)
        self.assertEqual(self.call(b, "orders/O001")["item"]["total_order_value"], 600)
        self.call(a, "shipments/SH001/lines/P001", "PUT", {"shipped_quantity": 15})
        self.call(a, "shipments/SH001/status", "PATCH", {"status": "In-Transit"})
        self.call(a, "shipments/SH001/status", "PATCH", {"status": "Completed"})
        self.assertEqual(self.call(b, "shipments/SH001")["item"]["status"], "Pending")
        self.assertEqual(self.call(b, "shipments/SH001")["lines"], [])
        self.assertEqual(self.call(b, "inventory")[0]["quantity_on_hand"], 40)
        self.assertEqual([r["quantity_on_hand"] for r in self.call(a, "inventory")], [5, 15])
        self.assertEqual(len(self.call(a, "alerts")), 1)
        self.assertEqual(self.call(b, "alerts"), [])
        self.assertEqual(self.call(a, "dashboard")["metrics"]["stock"], 20)
        self.assertEqual(self.call(b, "dashboard")["metrics"]["stock"], 40)
        self.call(a, "products/P001", "PUT", {"product_id": "P001", "product_name": "Alpha",
                  "unit": "cái", "min_reorder_level": 50, "unit_price": "10"})
        self.assertEqual(len(self.call(a, "alerts")), 2)
        self.assertEqual(self.call(b, "alerts"), [])
        self.assertEqual(self.call(b, "products")[0]["min_reorder_level"], 10)

    @unittest.skipUnless(os.getenv("G3_WORKSPACE_TEST_SQL"), "Opt in to direct checks on the same disposable MySQL used by the test app.")
    def test_composite_foreign_keys_and_bom_scope(self):
        from backend.database import session
        from pymysql.err import IntegrityError, OperationalError

        a, b = client(), client()
        ua, _ = self.new(a)
        ub, _ = self.new(b)
        wa, wb = ua["workspace_id"], ub["workspace_id"]
        self.call(a, "warehouses", "POST", {"warehouse_id": "W001", "warehouse_name": "A", "location_address": "HN", "capacity": 10}, 201)
        self.call(b, "warehouses", "POST", {"warehouse_id": "W002", "warehouse_name": "B", "location_address": "HN", "capacity": 10}, 201)
        for browser in (a, b):
            for product in ("P001", "P002"):
                self.call(browser, "products", "POST", {"product_id": product, "product_name": product,
                          "unit": "cái", "min_reorder_level": 0, "unit_price": "0"}, 201)
        with session() as cursor:
            with self.assertRaises(IntegrityError):
                cursor.execute("INSERT INTO inventory (workspace_id, warehouse_id, product_id) VALUES (%s,'W002','P001')", (wa,))
            sql = "INSERT INTO product_structure (workspace_id, parent_product_id, child_component_id, quantity_required) VALUES (%s,%s,%s,1)"
            cursor.execute(sql, (wa, "P001", "P002"))
            cursor.execute(sql, (wb, "P002", "P001"))
            with self.assertRaisesRegex(OperationalError, "indirect cycle"):
                cursor.execute(sql, (wa, "P002", "P001"))
        self.assertEqual(self.call(a, "products/P001/bom")[0]["child_component_id"], "P002")
        self.assertEqual(self.call(b, "products/P001/bom"), [])
