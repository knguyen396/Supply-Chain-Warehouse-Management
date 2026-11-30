import { formatAddress, loadAddressDirectory, matchAddress } from "./address.js";

const find = (selector, root = document) => root.querySelector(selector);
const screen = find("#screen");
const modal = find("#modal");
const modalContent = find("#modal-content");
const pageAction = find("#page-action");
const dashboardShortcuts = find("#dashboard-shortcuts");
let account = null;
const roleLabels = { admin: "Quản trị viên", warehouse: "Nhân viên kho", procurement: "Nhân viên mua hàng", logistics: "Nhân viên vận chuyển" };
const canRead = (key) => account?.read.includes(key);
const canWrite = (key) => account?.write.includes(key);
const number = new Intl.NumberFormat("vi-VN");
const currency = new Intl.NumberFormat("vi-VN", { style: "currency", currency: "VND", maximumFractionDigits: 2 });
const shipmentStates = ["Pending", "In-Transit", "Completed", "Canceled"];
const orderStates = ["Pending", "Completed", "Canceled"];
const statusLabels = {
  Pending: "Chờ xử lý", "In-Transit": "Đang vận chuyển", Completed: "Hoàn tất",
  Canceled: "Đã hủy", Resolved: "Đã xử lý", "Low Stock": "Dưới ngưỡng", "Sufficient Stock": "Đủ tồn"
};
const headings = {
  dashboard: ["Tổng quan", "Theo dõi tồn kho, vận chuyển và cảnh báo nhập hàng."],
  warehouses: ["Kho hàng", "Quản lý kho và xem sản phẩm đang lưu tại từng địa điểm."],
  products: ["Sản phẩm & BOM", "Quản lý sản phẩm, ngưỡng nhập và cấu trúc linh kiện."],
  inventory: ["Tồn kho", "Tra cứu và điều chỉnh số lượng theo kho và sản phẩm."],
  suppliers: ["Nhà cung cấp", "Quản lý thông tin liên hệ và xem các đơn nhập liên quan."],
  orders: ["Đơn nhập hàng", "Tạo đơn nhập hàng, thêm sản phẩm và theo dõi tổng tiền."],
  shipments: ["Chuyển kho", "Tạo chuyến và theo dõi hàng đi giữa các kho."],
  alerts: ["Cảnh báo nhập hàng", "Kiểm tra các mặt hàng dưới ngưỡng nhập và xử lý cảnh báo."],
  users: ["Tài khoản", "Tạo tài khoản và gán vai trò cho từng người dùng."]
};
const iconPaths = [
  "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  "M3 21V9l9-6 9 6v12z M8 21V12h8v9",
  "M3 7l9-4 9 4v10l-9 4-9-4z M3 7l9 4 9-4 M12 11v10",
  "M4 5h16v15H4z M4 9h16 M9 13h6",
  "M3 21v-3a4 4 0 0 1 4-4h5a4 4 0 0 1 4 4v3 M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8 M20 21v-4",
  "M6 3h12v18H6z M9 8h6 M9 12h6 M9 16h3",
  "M3 6h12v11H3z M15 10h4l2 3v4h-6 M7 19h.1 M18 19h.1",
  "M5 17c1-2 2-3 2-7a5 5 0 0 1 10 0c0 4 1 5 2 7z M10 21h4"
];

function element(tag, className = "", ...children) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  for (const child of children.flat()) {
    if (child !== undefined && child !== null && child !== false) node.append(child instanceof Node ? child : String(child));
  }
  return node;
}

function icon(index) {
  const namespace = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(namespace, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  const path = document.createElementNS(namespace, "path");
  Object.entries({ d: iconPaths[index], fill: "none", stroke: "currentColor", "stroke-width": "1.7",
    "stroke-linecap": "round", "stroke-linejoin": "round" }).forEach(([name, value]) => path.setAttribute(name, value));
  svg.append(path);
  return svg;
}

function button(label, action, kind = "secondary") {
  const node = element("button", kind, label);
  node.type = "button";
  node.addEventListener("click", async () => {
    node.disabled = true;
    try { await action(); }
    catch (error) { notify(error.message, true); }
    finally { node.disabled = false; }
  });
  return node;
}

async function api(path, method = "GET", payload, expectedWorkspace = account?.workspace_id) {
  const options = { method, headers: { "X-G3-Request": "1" } };
  if (expectedWorkspace) options.headers["X-G3-Workspace"] = expectedWorkspace;
  if (payload !== undefined) {
    const csv = payload instanceof Blob;
    options.headers["Content-Type"] = csv ? "text/csv" : "application/json";
    options.body = csv ? payload : JSON.stringify(payload);
  }
  const response = await fetch("/api/" + path, options).catch(() => {
    throw new Error("Không kết nối được ứng dụng. Hãy tải lại trang.");
  });
  if (response.status === 204) return;
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 401 && account) showLogin("Phiên đăng nhập đã hết hạn.");
    const error = new Error(body.detail || "Yêu cầu không thành công.");
    error.status = response.status;
    throw error;
  }
  return body;
}

let noticeTimer;
function notify(message, error = false) {
  const notice = find("#notice");
  notice.textContent = message;
  notice.className = error ? "error" : "";
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => { notice.textContent = ""; }, 5000);
}

function pill(value) {
  return element("span", "pill " + String(value).toLowerCase().replaceAll(" ", "-"), statusLabels[value] || value);
}

const formatNumber = (value) => /^[0-9]+$/.test(String(value)) ? number.format(BigInt(value)) : number.format(Number(value) || 0);
const formatDate = (value) => value ? value.replace("T", " ").slice(0, 16) : "—";
const money = (value) => currency.format(Number(value));
const actionCell = (...items) => element("div", "actions", items);
const linked = (label, hash) => Object.assign(element("a", "", label), { href: hash });
const column = (label, key, format = (value) => value ?? "—") => [label, (row) => format(row[key])];

function table(data, columns) {
  if (!data.length) return element("p", "state", "Không có dữ liệu phù hợp.");
  const header = element("tr", "", columns.map(([label]) => {
    const cell = element("th", "", label);
    cell.scope = "col";
    return cell;
  }));
  const body = data.map((row) => element("tr", "", columns.map(([, render]) => element("td", "", render(row)))));
  return element("div", "table-wrap", element("table", "", element("thead", "", header), element("tbody", "", body)));
}

function panel(title, content, link) {
  return element("section", "panel", title && element("div", "panel-heading", element("h2", "", title), link), content);
}

function selectInput(options, value = "") {
  const input = element("select");
  for (const [key, label] of options) input.append(Object.assign(element("option", "", label), { value: key }));
  input.value = value;
  return input;
}

function filtered(data, columns, config = {}) {
  const { filters = [], searchKeys = [], initialQuery = "" } = config;
  const toolbar = element("div", "toolbar");
  const input = Object.assign(element("input"), { type: "search", placeholder: "Tìm theo mã hoặc tên", value: initialQuery });
  input.setAttribute("aria-label", "Tìm theo mã hoặc tên");
  if (searchKeys.length) toolbar.append(input);
  const criteria = filters.map(([label, key, options, initial]) => {
    const control = selectInput([["", label], ...options], initial);
    control.setAttribute("aria-label", label);
    toolbar.append(control);
    return [key, control];
  });
  const result = element("div");
  function refresh() {
    const q = input.value.trim().toLocaleLowerCase("vi");
    const shown = data.filter((row) =>
      (!q || searchKeys.some((key) => String(row[key] ?? "").toLocaleLowerCase("vi").includes(q))) &&
      criteria.every(([key, control]) => !control.value || String(row[key]) === control.value));
    result.replaceChildren(table(shown, columns));
  }
  input.addEventListener("input", refresh);
  criteria.forEach(([, control]) => control.addEventListener("change", refresh));
  refresh();
  return element("div", "panel", toolbar, result);
}

function openModal(title, content) {
  find("#modal-title").textContent = title;
  modalContent.replaceChildren(content);
  if (!modal.open) modal.showModal();
}

function makeForm(fields, onSubmit, label = "Lưu") {
  const form = element("form");
  const inputs = fields.map((field) => {
    const input = field.options
      ? selectInput([["", "Chọn " + field.label.toLowerCase()], ...field.options], String(field.value ?? ""))
      : Object.assign(element("input"), { type: field.type || "text", value: field.value ?? "" });
    input.name = field.name;
    if (field.autocomplete) input.autocomplete = field.autocomplete;
    input.required = !field.optional;
    input.readOnly = Boolean(field.readOnly);
    if (field.maxLength) input.maxLength = field.maxLength;
    if (field.minLength) input.minLength = field.minLength;
    if (field.uppercase) input.addEventListener("input", () => {
      const start = input.selectionStart;
      const end = input.selectionEnd;
      input.value = input.value.replace(/[a-z]/g, (letter) => letter.toUpperCase());
      input.setSelectionRange(start, end);
    });
    if (field.pattern) input.pattern = field.pattern;
    if (field.min !== undefined) input.min = field.min;
    if (field.max !== undefined) input.max = field.max;
    if (field.step) input.step = field.step;
    if (field.digitsOnly) {
      input.inputMode = "numeric";
      input.autocomplete = "tel-national";
      input.addEventListener("input", () => {
        const digits = input.value.replace(/[^0-9]/g, "").slice(0, field.maxLength);
        if (input.value !== digits) input.value = digits;
      });
    }
    return [field, input];
  });
  const errorBox = element("p", "form-error");
  errorBox.setAttribute("role", "alert");
  const submit = Object.assign(element("button", "primary", label), { type: "submit" });
  form.append(
    element("div", "fields", inputs.map(([field, input]) => element("label", "", field.label, input))),
    errorBox,
    element("div", "form-actions", submit)
  );
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    submit.disabled = true;
    errorBox.textContent = "";
    const payload = Object.fromEntries(inputs.filter(([, input]) => !input.disabled).map(([field, input]) => [
      field.name, field.optional && !input.value ? null : field.type === "number" && field.step !== "0.01" ? Number(input.value) : input.value
    ]));
    try { await onSubmit(payload); }
    catch (error) { errorBox.textContent = error.message; }
    finally { submit.disabled = false; }
  });
  for (const [field, input] of inputs) {
    if (!field.digitsOnly && !field.uniqueNameValues && !field.uniquePhoneValues && !field.emailAddress && !field.addressLine) continue;
    const message = element("small", "field-error");
    message.setAttribute("aria-live", "polite");
    const refreshError = () => {
      let error = "";
      if (field.addressLine && (!input.value.trim() || !/[\p{L}\p{N}]/u.test(input.value) || !/^[\p{L}\p{N} ,.\/#-]+$/u.test(input.value))) {
        error = "Use letters, numbers, spaces, and , . / - # only; enter the address on one line.";
      } else if (field.emailAddress && (!input.value || /\s/.test(input.value) || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(input.value))) {
        error = "Enter a valid email address without spaces.";
      } else if (field.digitsOnly && !/^[0-9]{11}$/.test(input.value)) {
        error = "Invalid format. Enter exactly 11 digits, e.g. 09123456789.";
      } else if (field.uniqueNameValues && input.value && !input.value.trim()) {
        error = "Supplier name cannot be blank.";
      } else if (field.uniqueNameValues && field.uniqueNameValues.some((value) =>
        value.trim().normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLocaleLowerCase("vi") ===
        input.value.trim().normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLocaleLowerCase("vi"))) {
        error = "A supplier with this name already exists.";
      } else if (field.uniquePhoneValues && field.uniquePhoneValues.includes(input.value)) {
        error = "This phone number is already used by another supplier.";
      }
      input.setCustomValidity(error);
      message.textContent = error;
      message.hidden = !error;
    };
    input.addEventListener("input", refreshError);
    input.addEventListener("blur", refreshError);
    input.parentElement.append(message);
    refreshError();
  }
  return form;
}

const id = (name, label) => ({ name, label, maxLength: 10, pattern: "[A-Za-z0-9_\\-]+" });
const textField = (name, label, maxLength = 100, optional = false) => ({ name, label, maxLength, optional });
const qty = (name, label, min = 0, max) => ({
  name, label, type: "number", min, step: "1",
  ...(max === undefined ? {} : { max })
});
const price = (label) => ({ name: "unit_price", label, type: "number", min: 0, step: "0.01" });
const optionsFor = (records, idKey, nameKey) => records.map((record) => [record[idKey], record[idKey] + " · " + record[nameKey]]);
const statusOptions = (values) => values.map((value) => [value, statusLabels[value]]);

function formModal(title, fields, save, configure) {
  const form = makeForm(fields, async (data) => {
    await save(data);
    modal.close();
    notify("Đã lưu thay đổi.");
    await render();
  });
  configure?.(form);
  openModal(title, form);
}

async function warehouseForm(row) {
  const request = renderId;
  const provinces = await loadAddressDirectory();
  if (request !== renderId || !canWrite("warehouses")) return;
  const existing = row ? matchAddress(row.location_address, provinces) : null;
  const legacy = Boolean(row && !existing);
  const fields = [
    { ...id("warehouse_id", "Mã kho"), uppercase: !row, readOnly: Boolean(row), value: row?.warehouse_id },
    { ...textField("warehouse_name", "Tên kho"), value: row?.warehouse_name },
    ...(legacy ? [{ name: "address_mode", label: "Địa chỉ kho", value: "keep", options: [
      ["keep", "Giữ địa chỉ hiện có"], ["replace", "Nhập địa chỉ mới"]
    ] }] : []),
    { ...textField("street", "Số nhà và tên đường", 3800), value: existing?.street },
    { name: "province", label: "Tỉnh/Thành phố", options: provinces.map(({ code, name }) => [code, name]), value: existing?.province },
    { name: "ward", label: "Phường/Xã/Đặc khu", options: [], value: existing?.ward },
    { ...qty("capacity", "Sức chứa", 1), value: row?.capacity }
  ];
  formModal(row ? "Sửa kho" : "Thêm kho", fields, (payload) => {
    const { address_mode, province, ward, street, ...warehouse } = payload;
    warehouse.location_address = address_mode === "keep" ? row.location_address : formatAddress(street, province, ward, provinces);
    return api(row ? "warehouses/" + encodeURIComponent(row.warehouse_id) : "warehouses", row ? "PUT" : "POST", warehouse);
  }, (form) => {
    const { province, ward, street, address_mode: mode } = form.elements;
    const wardOptions = (value = "") => {
      const wards = provinces.find(({ code }) => code === province.value)?.wards ?? [];
      ward.replaceChildren(...selectInput([["", "Chọn phường/xã/đặc khu"], ...wards], value).children);
      ward.value = value;
      ward.disabled = !wards.length || mode?.value === "keep";
    };
    const refresh = () => {
      const keep = mode?.value === "keep";
      for (const input of [street, province, ward]) {
        input.closest("label").hidden = keep;
        input.disabled = keep;
      }
      wardOptions(ward.value);
    };
    province.addEventListener("change", () => wardOptions());
    const source = linked("Địa Chỉ Việt (CC BY 4.0)", "https://diachiviet.com/du-lieu-mo/");
    const addressNote = element("p", "muted form-note", "Danh mục hành chính: ", source);
    form.insertBefore(addressNote, find(".form-error", form));
    if (mode) {
      form.insertBefore(element("p", "muted form-note", "Địa chỉ đã lưu: " + row.location_address), find(".form-error", form));
      mode.addEventListener("change", refresh);
    }
    wardOptions(existing?.ward);
    refresh();
  });
}

const catalogs = {
  warehouses: {
    label: "kho", fields: [id("warehouse_id", "Mã kho"), textField("warehouse_name", "Tên kho")],
    columns: [column("Mã kho", "warehouse_id"), column("Tên kho", "warehouse_name"),
      column("Địa chỉ", "location_address"), column("Sức chứa", "capacity", formatNumber)],
    extra: (row) => button("Xem tồn kho", () => { location.hash = "inventory/" + encodeURIComponent(row.warehouse_id); })
  },
  products: {
    label: "sản phẩm", fields: [id("product_id", "Mã sản phẩm"), textField("product_name", "Tên sản phẩm"),
      textField("unit", "Đơn vị", 20), qty("min_reorder_level", "Ngưỡng nhập"), price("Đơn giá")],
    columns: [column("Mã", "product_id"), column("Sản phẩm", "product_name"), column("Đơn vị", "unit"),
      column("Ngưỡng nhập", "min_reorder_level", formatNumber), column("Đơn giá", "unit_price", money)],
    extra: (row) => button("Xem BOM", async () => {
      const data = await api("products/" + encodeURIComponent(row.product_id) + "/bom");
      openModal("BOM · " + row.product_name, table(data, [column("Cấp", "depth"), column("Mã cha", "parent_product_id"),
        column("Linh kiện", "product_name"), column("SL mỗi cấp", "quantity_required", formatNumber),
        column("SL quy đổi", "total_quantity", formatNumber)]));
    })
  },
  suppliers: {
    label: "nhà cung cấp", fields: [id("supplier_id", "Mã nhà cung cấp"), textField("supplier_name", "Tên nhà cung cấp"),
      { ...textField("contact_email", "Email", 100), type: "email", emailAddress: true },
      { ...textField("phone_number", "Điện thoại", 11), type: "tel", digitsOnly: true },
      { ...textField("address", "Địa chỉ", 100), addressLine: true }],
    columns: [column("Mã", "supplier_id"), column("Nhà cung cấp", "supplier_name"), column("Email", "contact_email"),
      column("Điện thoại", "phone_number"), column("Địa chỉ", "address")],
    extra: (row) => button("Xem đơn nhập", () => { location.hash = "orders/" + encodeURIComponent(row.supplier_id); })
  }
};

async function catalog(key) {
  const data = await api(key);
  const config = catalogs[key];
  const keyField = config.fields[0].name;
  function edit(row) {
    if (key === "warehouses") return warehouseForm(row);
    const editing = Boolean(row);
    formModal((editing ? "Sửa " : "Thêm ") + config.label, config.fields.map((field) => ({
      ...field,
      ...(key === "suppliers" && field.name === "supplier_name"
        ? { uniqueNameValues: data.filter((item) => item.supplier_id !== row?.supplier_id).map((item) => item.supplier_name) }
        : {}),
      ...(key === "suppliers" && field.name === "phone_number"
        ? { uniquePhoneValues: data.filter((item) => item.supplier_id !== row?.supplier_id).map((item) => item.phone_number) }
        : {}),
      value: row?.[field.name] ?? (field.name === "min_reorder_level" ? 0 : ""), readOnly: editing && field.name === keyField
    })), (payload) => api(editing ? key + "/" + encodeURIComponent(row[keyField]) : key, editing ? "PUT" : "POST", payload));
  }
  const columns = [...config.columns, ["Thao tác", (row) => actionCell(
    config.extra(row),
    canWrite(key) && button("Sửa", () => edit(row)),
    canWrite(key) && button("Xóa", async () => {
      if (!confirm("Xóa " + config.label + " " + row[keyField] + "?")) return;
      await api(key + "/" + encodeURIComponent(row[keyField]), "DELETE");
      notify("Đã xóa bản ghi.");
      await render();
    }, "danger")
  )]];
  return { body: filtered(data, columns, { searchKeys: config.fields.slice(0, 2).map((field) => field.name) }),
    action: canWrite(key) && ["Thêm " + config.label, async () => {
      const request = renderId;
      pageAction.disabled = true;
      try { await edit(); }
      catch (error) { if (request === renderId) notify(error.message, true); }
      finally { pageAction.disabled = false; }
    }] };
}

const alertColumns = [column("Sản phẩm", "product_name"), column("Kho", "warehouse_name"),
  column("Tồn hiện tại", "quantity_on_hand", formatNumber), column("Ngưỡng nhập", "min_reorder_level", formatNumber),
  column("Trạng thái", "status", pill)];

async function dashboard() {
  const data = await api("dashboard");
  const metricsConfig = [
    ["warehouses", "Kho hàng", 1, "warehouses"],
    ["products", "Sản phẩm", 2, "products"],
    ["stock", "Tổng số lượng tồn", 3, "inventory"],
    ["shipments", "Chuyến hàng", 6, "shipments"],
    ["alerts", "Cảnh báo đang mở", 7, "alerts"]
  ];
  const metrics = element("div", "metrics", metricsConfig.filter(([key]) => Object.hasOwn(data.metrics, key)).map(([key, label, symbol, page]) =>
    Object.assign(element("a", "metric metric-" + key,
      element("span", "metric-icon", icon(symbol)),
      element("div", "metric-value", element("span", "", label), element("strong", "", formatNumber(data.metrics[key])))),
    { href: "#" + page })));
  const maxStock = Math.max(1, ...data.by_warehouse.map((row) => Number(row.stock)));
  const chart = element("div", "chart", data.by_warehouse.length ? data.by_warehouse.map((row) => {
    const bar = element("span", "bar");
    bar.style.width = Number(row.stock) / maxStock * 100 + "%";
    return element("div", "", element("div", "bar-label", row.warehouse_name, element("strong", "", formatNumber(row.stock))),
      element("div", "bar-track", bar));
  }) : element("p", "state", "Chưa có kho hàng."));
  const counts = new Map(data.shipment_status.map((row) => [row.status, row.total]));
  const statuses = element("div", "summary", shipmentStates.map((state) =>
    element("div", "", pill(state), element("strong", "", formatNumber(counts.get(state) ?? 0)))));
  return { body: element("div", "", metrics, element("div", "dashboard-grid",
    panel("Tồn kho theo địa điểm", chart, linked("Xem tồn kho", "#inventory")),
    canRead("shipments") && panel("Trạng thái chuyến hàng", statuses, linked("Xem chuyến hàng", "#shipments"))),
  canRead("alerts") && panel("Cảnh báo đang mở", table(data.alerts, alertColumns), linked("Tất cả cảnh báo", "#alerts"))) };
}

async function inventory(initial) {
  const [data, warehouses, products] = await Promise.all([
    api("inventory"), canWrite("inventory") ? api("warehouses") : [],
    canWrite("inventory") ? api("products") : []
  ]);
  const warehouseOptions = canWrite("inventory") ? optionsFor(warehouses, "warehouse_id", "warehouse_name")
    : [...new Map(optionsFor(data, "warehouse_id", "warehouse_name"))];
  const productOptions = optionsFor(products, "product_id", "product_name");
  function adjust(row) {
    const fields = row
      ? [id("warehouse_id", "Kho"), id("product_id", "Sản phẩm")].map((field) => ({ ...field, readOnly: true, value: row[field.name] }))
      : [{ name: "warehouse_id", label: "Kho", options: warehouseOptions, value: initial },
        { name: "product_id", label: "Sản phẩm", options: productOptions }];
    formModal("Cập nhật tồn kho", [...fields, { ...qty("quantity_on_hand", "Số lượng thực tế"), value: row?.quantity_on_hand ?? 0 }],
      ({ warehouse_id, product_id, quantity_on_hand }) =>
        api("inventory/" + encodeURIComponent(warehouse_id) + "/" + encodeURIComponent(product_id), "PUT", { quantity_on_hand }));
  }
  return { body: filtered(data, [
    column("Kho", "warehouse_name"), column("Mã sản phẩm", "product_id"), column("Sản phẩm", "product_name"),
    column("Số lượng", "quantity_on_hand", formatNumber), column("Đơn vị", "unit"),
    column("Ngưỡng nhập", "min_reorder_level", formatNumber), column("Tình trạng", "stock_status", pill),
    column("Cập nhật", "last_updated", formatDate),
    ...(canWrite("inventory") ? [["Thao tác", (row) => button("Điều chỉnh", () => adjust(row))]] : [])
  ], { searchKeys: ["product_id", "product_name"], filters: [
    ["Tất cả kho", "warehouse_id", warehouseOptions, initial],
    ["Tất cả tình trạng", "stock_status", statusOptions(["Low Stock", "Sufficient Stock"])]
  ] }), action: canWrite("inventory") && ["Cập nhật tồn", () => adjust()] };
}

async function alerts() {
  const data = await api("alerts");
  return { body: filtered(data, [...alertColumns, column("Thời điểm", "alert_date", formatDate),
    ["Thao tác", (row) => row.status === "Pending" && canWrite("alerts") ? button("Đánh dấu đã xử lý", async () => {
      await api("alerts/" + encodeURIComponent(row.alert_id) + "/resolve", "PATCH");
      notify("Đã xử lý cảnh báo.");
      await render();
    }) : "—"]
  ], { searchKeys: ["product_name", "product_id", "warehouse_name", "alert_id"],
    filters: [["Tất cả trạng thái", "status", statusOptions(["Pending", "Resolved"])]] }) };
}

function localDateTime() {
  const now = new Date();
  return new Date(now.valueOf() - now.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}

async function workflow(key, initial) {
  const shipping = key === "shipments";
  const lookup = shipping ? "warehouses" : "suppliers";
  const [data, records] = await Promise.all([api(key), api(lookup)]);
  const lookupOptions = shipping ? optionsFor(records, "warehouse_id", "warehouse_name") : optionsFor(records, "supplier_id", "supplier_name");
  const keyField = shipping ? "shipment_id" : "order_id";
  const columns = shipping
    ? [column("Mã chuyến", keyField), column("Mã theo dõi", "tracking_number"), column("Kho nguồn", "source_name"),
      column("Kho đích", "destination_name"), column("Ngày đi", "dispatch_date", formatDate)]
    : [column("Mã đơn", keyField), column("Nhà cung cấp", "supplier_name"), column("Ngày đặt", "order_date"),
      column("Tổng tiền", "total_order_value", money)];
  function create() {
    const now = localDateTime();
    const fields = shipping
      ? [id(keyField, "Mã chuyến"), textField("tracking_number", "Mã theo dõi", 50),
        { name: "source_warehouse_id", label: "Kho nguồn", options: lookupOptions },
        { name: "dest_warehouse_id", label: "Kho đích", options: lookupOptions },
        { name: "dispatch_date", label: "Ngày đi", type: "datetime-local", value: now },
        { name: "estimated_arrival", label: "Ngày đến dự kiến", type: "datetime-local", value: now }]
      : [id(keyField, "Mã đơn"), { name: "supplier_id", label: "Nhà cung cấp", options: lookupOptions, value: initial },
        { name: "order_date", label: "Ngày đặt", type: "date", value: now.slice(0, 10) }];
    openModal(shipping ? "Tạo chuyến nháp" : "Tạo đơn nhập hàng",makeForm(fields, async (payload) => {
      const created = await api(key, "POST", payload);
      notify(shipping ? "Đã tạo chuyến nháp." : "Đã tạo đơn nhập hàng.");
      await render();
      await detail(key, created[keyField]);
    }, shipping ? "Tạo chuyến nháp" : "Tạo đơn nhập hàng"));
  }
  return { body: filtered(data, [...columns, column("Trạng thái", "status", pill),
    ["Thao tác", (row) => button("Xem chi tiết", () => detail(key, row[keyField]))]
  ], { searchKeys: shipping ? [keyField, "tracking_number", "source_name", "destination_name"] : [keyField, "supplier_name"],
    filters: [["Tất cả trạng thái", "status", statusOptions(shipping ? shipmentStates : orderStates)],
      [shipping ? "Tất cả kho nguồn" : "Tất cả nhà cung cấp", shipping ? "source_warehouse_id" : "supplier_id", lookupOptions, initial]] }),
  action: [shipping ? "Tạo chuyến hàng" : "Tạo đơn nhập", create] };
}

async function detail(key, recordId) {
  const shipping = key === "shipments";
  const base = key + "/" + encodeURIComponent(recordId);
  const { item, lines } = await api(base);
  const draft = item.status === "Pending";
  const products = draft ? await api("products") : [];
  const quantityKey = shipping ? "shipped_quantity" : "order_quantity";
  const header = element("div", "detail-header", pill(item.status), element("span", "muted", shipping
    ? item.source_name + " · " + item.destination_name + " · " + formatDate(item.dispatch_date) + " / " + formatDate(item.estimated_arrival)
    : item.supplier_name + " · Tổng " + money(item.total_order_value)));

  function lineForm(line) {
    const field = line ? { ...id("product_id", "Mã sản phẩm"), readOnly: true, value: line.product_id }
      : { name: "product_id", label: "Sản phẩm", options: optionsFor(products, "product_id", "product_name") };
    const quantityLabel = shipping ? "Số lượng" : "Số lượng (1–10,000)";
    const fields = [
      field,
      {
        ...qty(quantityKey, quantityLabel, 1, shipping ? undefined : 10000),
        value: line?.[quantityKey] ?? 1
      }
    ];
    if (!shipping) {
      fields.push({
        ...price("Đơn giá (0–99,999,999.99)"),
        max: 99999999.99,
        value: line?.unit_price ?? ""
      });
    }
    const form = makeForm(fields, async ({ product_id, ...payload }) => {
      await api(base + "/lines/" + encodeURIComponent(product_id), "PUT", payload);
      notify("Đã lưu dòng sản phẩm.");
      await render();
      await detail(key, recordId);
    }, line ? "Lưu dòng" : "Thêm hoặc cập nhật");
    lineEditor.replaceChildren(form);
    if (line) lineEditor.append(button("Quay lại thêm sản phẩm", () => lineForm()));
    if (line) find("input[name='" + quantityKey + "']", form).focus();
  }

  function change(label, status, kind = "secondary") {
    return button(label, async () => {
      if (!confirm(label + " cho " + recordId + "?")) return;
      await api(base + "/status", "PATCH", { status });
      notify("Đã cập nhật trạng thái.");
      await render();
      await detail(key, recordId);
    }, kind);
  }

  if (draft) header.append(change(shipping ? "Bắt đầu vận chuyển" : "Hoàn tất đơn", shipping ? "In-Transit" : "Completed", "primary"),
    change(shipping ? "Hủy chuyến" : "Hủy đơn", "Canceled", "danger"));
  if (shipping && item.status === "In-Transit") header.append(change("Hoàn tất chuyển kho", "Completed", "primary"));

  const columns = [column("Mã sản phẩm", "product_id"), column("Sản phẩm", "product_name"), column("Số lượng", quantityKey, formatNumber)];
  if (shipping) columns.push(column("Tồn tại kho nguồn", "source_stock", formatNumber));
  else columns.push(column("Đơn giá", "unit_price", money), column("Thành tiền", "line_total", money));
  const lineEditor = element("div", "line-form");
  if (draft) {
    columns.push(["Thao tác", (line) => actionCell(button("Sửa", () => lineForm(line)), button("Xóa", async () => {
      if (!confirm("Xóa " + line.product_name + " khỏi bản nháp?")) return;
      await api(base + "/lines/" + encodeURIComponent(line.product_id), "DELETE");
      notify("Đã xóa dòng sản phẩm.");
      await render();
      await detail(key, recordId);
    }, "danger"))]);
    lineForm();
  }
  openModal((shipping ? "Chuyến " : "Đơn ") + recordId, element("div", "", header, table(lines, columns), draft && lineEditor));
}

async function users() {
  const records = await api("users");
  const options = Object.entries(roleLabels);
  const roleField = { name: "role", label: "Vai trò", options };
  return {
    body: panel("Danh sách tài khoản", table(records, [
      column("Tên đăng nhập", "username"), column("Vai trò", "role", (role) => roleLabels[role]),
      ["Thao tác", (row) => row.user_id === account.user_id ? "Tài khoản của bạn" :
        button("Đổi vai trò", () => formModal("Đổi vai trò · " + row.username,
          [{ ...roleField, value: row.role }],
          (payload) => api("users/" + row.user_id + "/role", "PATCH", payload)))]
    ])),
    action: ["Thêm tài khoản", () => formModal("Tạo tài khoản", [
      textField("username", "Tên đăng nhập", 32),
      { name: "password", label: "Mật khẩu (ít nhất 12 ký tự)", type: "password", minLength: 12, maxLength: 128, autocomplete: "new-password" },
      { name: "password_confirmation", label: "Xác nhận mật khẩu", type: "password", minLength: 12, maxLength: 128, autocomplete: "new-password" },
      roleField
    ], ({ password_confirmation, ...payload }) => {
      if (password_confirmation !== payload.password) throw new Error("Hai mật khẩu không khớp.");
      return api("users", "POST", payload);
    }, (form) => {
      const { password, password_confirmation: confirmation } = form.elements;
      const feedback = element("small", "form-error");
      feedback.setAttribute("aria-live", "polite");
      confirmation.after(feedback);
      const validate = () => {
        const message = confirmation.value && confirmation.value !== password.value ? "Hai mật khẩu không khớp." : "";
        confirmation.setCustomValidity(message);
        feedback.textContent = message;
      };
      password.addEventListener("input", validate);
      confirmation.addEventListener("input", validate);
    })]
  };
}

const navigation = find("#navigation");
const workspaceSelect = find("#workspace-select");
const csvAction = find("#csv-action");
const csvExamples = {
  warehouses: "warehouse_id,warehouse_name,location_address,capacity\nW001,Kho Hà Nội,12 Phố Huế,1000\n",
  products: "product_id,product_name,unit,min_reorder_level,unit_price\nP001,Bàn phím,cái,10,250000\n",
  inventory: "warehouse_id,product_id,quantity_on_hand\nW001,P001,55\n"
};
const csvLabels = {
  warehouse_id: "Mã kho", warehouse_name: "Tên kho", location_address: "Địa chỉ", capacity: "Sức chứa",
  product_id: "Mã sản phẩm", product_name: "Tên sản phẩm", unit: "Đơn vị tính",
  unit_price: "Đơn giá", min_reorder_level: "Ngưỡng nhập lại", quantity_on_hand: "Số lượng tồn"
};

function csvModal(kind) {
  const wid = account.workspace_id;
  const fileInput = Object.assign(element("input"), { type: "file", accept: ".csv,text/csv" });
  const content = element("div", "csv-panel");
  const mappingArea = element("div");
  const result = element("div");
  result.setAttribute("aria-live", "polite");
  let chosenFile;
  let selection = 0;
  fileInput.addEventListener("change", async () => {
    const revision = ++selection;
    const file = fileInput.files[0];
    chosenFile = file;
    mappingArea.replaceChildren();
    result.replaceChildren();
    if (!file) return;
    try {
      if (!file.name.toLowerCase().endsWith(".csv")) throw new Error("Hãy chọn file .csv.");
      if (file.size > 1024 * 1024) throw new Error("File CSV không được vượt quá 1 MB.");
      const description = await api("import/" + kind + "/inspect", "POST", file, wid);
      if (revision !== selection || wid !== account?.workspace_id) return;
      const mappings = description.fields.map((key) => [key,
        selectInput([["", description.optional.includes(key) ? "Dùng mặc định (0)" : "Chọn cột"], ...description.headers.map((h) => [h, h])],
          description.mapping[key] ?? "")]);
      function showPreview(info, query) {
        result.replaceChildren(element("div", "csv-preview",
          element("p", "", `${info.valid}/${info.total} dòng hợp lệ; ${info.error_count} lỗi.`),
          info.errors.length > 0 && element("ul", "", info.errors.map((e) => element("li", "", `Dòng ${e.line}: ${e.message}`))),
          info.error_count > info.errors.length && element("p", "muted", "Chỉ hiển thị 30 lỗi đầu tiên."),
          info.preview.length > 0 && element("p", "muted", "Xem tối đa 10 dòng hợp lệ:"),
          info.preview.length > 0 && table(info.preview, info.columns.map((key) => column(csvLabels[key], key))),
          !info.error_count && button("Xác nhận nhập", async () => {
            if (chosenFile !== file || wid !== account?.workspace_id) return;
            const saved = await api("import/" + kind + "?" + query + "&commit=true", "POST", file, wid);
            if (saved.error_count) {
              showPreview(saved, query);
              notify("Chưa ghi dữ liệu. Hãy kiểm tra lại file.", true);
              return;
            }
            modal.close();
            notify(`Đã nhập ${saved.inserted} dòng vào workspace.`);
            await render();
          }, "primary")
        ));
      }
      mappings.forEach(([, input]) => input.addEventListener("change", () => result.replaceChildren()));
      mappingArea.append(element("div", "fields", mappings.map(([key, input]) => element("label", "", csvLabels[key], input))),
        button("Xem trước", async () => {
          const values = () => JSON.stringify(Object.fromEntries(mappings.filter(([, input]) => input.value)
            .map(([key, input]) => [key, input.value])));
          const snapshot = values();
          const query = new URLSearchParams({ columns: snapshot }).toString();
          const info = await api("import/" + kind + "?" + query, "POST", file, wid);
          if (chosenFile === file && values() === snapshot && wid === account?.workspace_id) showPreview(info, query);
        }));
    } catch (error) {
      if (revision === selection) result.replaceChildren(element("p", "form-error", error.message));
    }
  });
  const download = button("Tải CSV mẫu", () => {
    const href = URL.createObjectURL(new Blob(["\uFEFF", csvExamples[kind]], { type: "text/csv;charset=utf-8" }));
    const link = Object.assign(element("a"), { href, download: kind + ".csv" });
    link.click();
    setTimeout(() => URL.revokeObjectURL(href), 1000);
  });
  content.append(element("p", "muted", "Dùng CSV UTF-8, tối đa 1 MB và 2.000 dòng. Nhập không ghi đè mã có sẵn."));
  if (kind === "inventory") {
    content.append(element("p", "muted", "Tạo hoặc nhập kho và sản phẩm trước khi nhập tồn kho."));
  }
  content.append(download, element("label", "", "File dữ liệu", fileInput), mappingArea, result);
  openModal("Nhập CSV · " + headings[kind][0], content);
}

function openWorkspace(user) {
  if (modal.open) modal.close();
  account = user;
  find("#login-screen").hidden = true;
  find(".layout").hidden = false;
  find("#account-label").textContent = user.username + " · " + roleLabels[user.role];
  workspaceSelect.replaceChildren(...user.workspaces.map((workspace) =>
    Object.assign(element("option", "", workspace.name), { value: workspace.workspace_id })));
  workspaceSelect.value = user.workspace_id;
  navigation.replaceChildren();
  Object.entries(headings).forEach(([key, [title]], index) => {
    if (!canRead(key) && !(key === "users" && user.role === "admin")) return;
    const link = linked(title, "#" + key);
    link.prepend(icon(key === "users" ? 4 : index));
    navigation.append(link);
  });
  render();
}

function showLogin(message = "", register = false) {
  ++renderId;
  account = null;
  if (modal.open) modal.close();
  screen.replaceChildren();
  find(".layout").hidden = true;
  find("#login-screen").hidden = false;
  find("#auth-title").textContent = register ? "Tạo workspace" : "Đăng nhập";
  find("#login-description").textContent = register ? "Bạn sẽ là quản trị viên của không gian mới." : "Tiếp tục vào không gian quản lý kho của bạn.";
  find("#auth-prompt").textContent = register ? "Đã có tài khoản?" : "Chưa có tài khoản?";
  const toggle = find("#auth-toggle");
  toggle.textContent = register ? "Quay lại đăng nhập" : "Đăng ký workspace riêng";
  toggle.onclick = () => {
    showLogin("", !register);
    find("#auth-title").focus();
  };
  const form = makeForm([
    ...(register ? [textField("workspace_name", "Tên không gian làm việc")] : []),
    { ...textField("username", "Tên đăng nhập", 32), autocomplete: "username" },
    { name: "password", label: "Mật khẩu", type: "password",
      minLength: register ? 12 : undefined, maxLength: 128, autocomplete: register ? "new-password" : "current-password" },
    ...(register ? [{ name: "password_confirmation", label: "Xác nhận mật khẩu", type: "password",
      minLength: 12, maxLength: 128, autocomplete: "new-password" }] : [])
  ], async ({ password_confirmation, ...payload }) => {
    if (register && password_confirmation !== payload.password) throw new Error("Hai mật khẩu không khớp.");
    openWorkspace(await api(register ? "auth/register" : "auth/login", "POST", payload));
  }, register ? "Tạo workspace" : "Đăng nhập");
  for (const input of form.querySelectorAll('input[type="password"]')) {
    const label = input.closest("label");
    const wrapper = element("div", "login-password");
    label.before(wrapper);
    input.id = "auth-" + input.name;
    const reveal = element("button", "", "Hiện");
    reveal.type = "button";
    reveal.setAttribute("aria-controls", input.id);
    const description = input.name === "password" ? "mật khẩu" : "mật khẩu xác nhận";
    reveal.setAttribute("aria-label", "Hiện " + description);
    reveal.addEventListener("click", () => {
      const showing = input.type === "password";
      input.type = showing ? "text" : "password";
      reveal.textContent = showing ? "Ẩn" : "Hiện";
      reveal.setAttribute("aria-label", (showing ? "Ẩn " : "Hiện ") + description);
    });
    wrapper.append(label, reveal);
  }
  if (register) form.elements.password.placeholder = "Ít nhất 12 ký tự";
  find(".form-error", form).textContent = message;
  find("#login-form").replaceChildren(form);
}

let renderId = 0;
async function render() {
  if (!account) return;
  const requestId = ++renderId;
  let [key = "", initial = ""] = location.hash.slice(1).split("/");
  if (!Object.hasOwn(headings, key)) key = "dashboard";
  if (!canRead(key) && !(key === "users" && account.role === "admin")) key = "dashboard";
  if (!/^[A-Za-z0-9_-]{0,10}$/.test(initial)) initial = "";
  for (const link of navigation.children) {
    if (link.hash === "#" + key) {
      link.setAttribute("aria-current", "page");
      const frame = navigation.getBoundingClientRect();
      const item = link.getBoundingClientRect();
      if (item.left < frame.left) navigation.scrollLeft += item.left - frame.left - 12;
      else if (item.right > frame.right) navigation.scrollLeft += item.right - frame.right + 12;
    } else link.removeAttribute("aria-current");
  }
  find("#page-title").textContent = headings[key][0];
  find("#page-description").textContent = headings[key][1];
  find(".page-heading").classList.toggle("dashboard-heading", key === "dashboard");
  dashboardShortcuts.hidden = key !== "dashboard";
  find('#dashboard-shortcuts a[href="#shipments"]').hidden = !canRead("shipments");
  pageAction.hidden = true;
  csvAction.hidden = account.role !== "admin" || !Object.hasOwn(csvExamples, key);
  csvAction.onclick = csvAction.hidden ? null : () => csvModal(key);
  screen.setAttribute("aria-busy", "true");
  screen.replaceChildren(element("div", "panel state", "Đang tải dữ liệu…"));
  try {
    const view = await (key === "dashboard" ? dashboard() : key === "inventory" ? inventory(initial)
      : key === "alerts" ? alerts() : key === "users" ? users()
      : key === "orders" || key === "shipments" ? workflow(key, initial) : catalog(key));
    if (requestId !== renderId) return;
    screen.replaceChildren(view.body);
    if (view.action) {
      pageAction.textContent = view.action[0];
      pageAction.onclick = view.action[1];
      pageAction.hidden = false;
    }
  } catch (error) {
    if (requestId === renderId) screen.replaceChildren(element("div", "panel state", element("p", "", error.message), button("Thử lại", render)));
  } finally {
    if (requestId === renderId) screen.removeAttribute("aria-busy");
  }
}

find("#modal-close").addEventListener("click", () => modal.close());
workspaceSelect.addEventListener("change", async () => {
  const previous = account.workspace_id;
  workspaceSelect.disabled = true;
  try {
    openWorkspace(await api("workspaces/switch", "POST", { workspace_id: workspaceSelect.value }));
  } catch (error) {
    workspaceSelect.value = previous;
    notify(error.message, true);
  } finally {
    workspaceSelect.disabled = false;
  }
});
find("#workspace-create").addEventListener("click", () => {
  openModal("Tạo workspace", makeForm([textField("name", "Tên không gian làm việc")], async (payload) => {
    openWorkspace(await api("workspaces", "POST", payload));
    notify("Đã tạo workspace mới.");
  }, "Tạo workspace"));
});
find(".skip-link").addEventListener("click", (event) => {
  event.preventDefault();
  find("#main-content").focus();
});
window.addEventListener("hashchange", () => {
  if (modal.open) modal.close();
  render();
});
find("#logout").addEventListener("click", async () => {
  try {
    await api("auth/logout", "POST");
    showLogin();
  } catch (error) {
    notify(error.message, true);
  }
});
api("auth/me").then(openWorkspace).catch((error) => showLogin(error.status === 401 ? "" : error.message));
