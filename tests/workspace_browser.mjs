import assert from "node:assert/strict";

const url = process.env.G3_WORKSPACE_TEST_URL;
const debuggerUrl = process.env.G3_TEST_CHROME_URL;
if (!url || !debuggerUrl) throw new Error("Set G3_WORKSPACE_TEST_URL and G3_TEST_CHROME_URL for the disposable browser test.");
const [tab] = (await (await fetch(debuggerUrl + "/json/list")).json()).filter((x) => x.type === "page");
const socket = new WebSocket(tab.webSocketDebuggerUrl);
await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject; });
let sequence = 0;
const pending = new Map();
socket.onmessage = ({ data }) => {
  const message = JSON.parse(data);
  if (!message.id || !pending.has(message.id)) return;
  const { resolve, reject } = pending.get(message.id);
  pending.delete(message.id);
  if (message.error) reject(new Error(message.error.message));
  else resolve(message.result);
};
function command(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = ++sequence;
    pending.set(id, { resolve, reject });
    socket.send(JSON.stringify({ id, method, params }));
  });
}
async function run(expression) {
  const result = await command("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
  if (result.exceptionDetails) throw new Error(result.exceptionDetails.exception?.description || "Browser error");
  return result.result.value;
}
async function wait(expression) {
  for (let i = 0; i < 100; i++) {
    if (await run(expression).catch(() => false)) return;
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
  throw new Error("Missing UI state: " + expression);
}
const shown = (value) => wait("document.body.innerText.includes(" + JSON.stringify(value) + ")");
const click = (value) => run(`[...document.querySelectorAll('button')].find((b) => b.textContent === ${JSON.stringify(value)} && b.getClientRects().length).click()`);
const noBooleanText = async () => {
  assert.doesNotMatch(await run('document.querySelector("#modal-content").innerText'), /\b(?:false|true)+\b/i);
};
const upload = (csv) => run(`(() => {
  const transfer = new DataTransfer();
  transfer.items.add(new File([${JSON.stringify(csv)}], "demo.csv", { type: "text/csv" }));
  const input = document.querySelector("#modal input[type=file]");
  input.files = transfer.files;
  input.dispatchEvent(new Event("change", { bubbles: true }));
})()`);
const submit = (selector, fields) => run(`(() => {
  const form = document.querySelector(${JSON.stringify(selector)});
  for (const [key,value] of Object.entries(${JSON.stringify(fields)})) form.elements.namedItem(key).value = value;
  form.requestSubmit();
})()`);

try {
  await command("Page.navigate", { url });
  await shown("Đăng ký workspace riêng");
  await click("Đăng ký workspace riêng");
  const name = "ui_" + crypto.randomUUID().slice(0, 8);
  const data = { workspace_name: "Kho UI A", username: name, password: "Disposable-1234", password_confirmation: "Disposable-different" };
  await submit("#login-form form", data);
  await shown("Hai mật khẩu không khớp.");
  await submit("#login-form form", { ...data, password_confirmation: data.password });
  await wait('document.querySelector("#workspace-select").selectedOptions[0]?.textContent === "Kho UI A"');
  await run('location.hash = "#warehouses"');
  await shown("Nhập CSV");
  await click("Nhập CSV");
  await noBooleanText();
  await upload("Code,Label,Địa chỉ,Sức chứa\nW001,Kho UI demo,Hà Nội,100\n");
  await shown("Xem trước");
  await run(`(() => {
    const selects = document.querySelectorAll("#modal select");
    selects[0].value = "Code";
    selects[1].value = "Label";
  })()`);
  await click("Xem trước");
  await shown("1/1 dòng hợp lệ");
  await noBooleanText();
  assert.equal(await run('document.querySelector("#screen").innerText.includes("Kho UI demo")'), false);
  await click("Xác nhận nhập");
  await wait('document.querySelector("#screen").innerText.includes("Kho UI demo")');
  await click("Thêm workspace");
  await submit("#modal form", { name: "Kho UI B" });
  await wait('document.querySelector("#workspace-select").selectedOptions[0]?.textContent === "Kho UI B"');
  assert.equal(await run('document.querySelector("#screen").innerText.includes("Kho UI demo")'), false);
  await run(`(() => {
    const x = document.querySelector("#workspace-select");
    x.value = x.options[0].value;
    x.dispatchEvent(new Event("change", { bubbles:true }));
  })()`);
  await wait('document.querySelector("#screen").innerText.includes("Kho UI demo")');
  await run('location.hash = "#products"');
  await wait('document.querySelector("#page-title").textContent.includes("Sản phẩm")');
  const products = "product_id,product_name,unit,min_reorder_level,unit_price\n" +
    Array.from({ length: 5 }, (_, index) => `CSV00${index + 1},"Sản phẩm, mẫu ${index + 1}",cái,10,250000\n`).join("");
  await click("Nhập CSV");
  await noBooleanText();
  await upload(products);
  await shown("Xem trước");
  await click("Xem trước");
  await shown("5/5 dòng hợp lệ; 0 lỗi.");
  await noBooleanText();
  await click("Xác nhận nhập");
  await wait('document.querySelector("#screen").innerText.includes("CSV005")');
  await click("Nhập CSV");
  await upload(products);
  await shown("Xem trước");
  await click("Xem trước");
  await shown("0/5 dòng hợp lệ; 5 lỗi.");
  await noBooleanText();
  assert.equal(await run('Array.from(document.querySelectorAll("#modal button")).some(b => b.textContent === "Xác nhận nhập")'), false);
  console.log("Browser: registration, workspace switching, CSV preview, import, duplicate handling and clean modal text passed.");
} finally {
  socket.close();
}
