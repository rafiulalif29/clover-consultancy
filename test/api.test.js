// Run with: npm test   (uses a temporary data folder, your real data is untouched)
const os = require("os"), fs = require("fs"), path = require("path"), assert = require("assert");
process.env.DATA_DIR = fs.mkdtempSync(path.join(os.tmpdir(), "clover-test-"));
process.env.ADMIN_KEY = "test-key";
process.env.RATE_LIMIT_MAX = "100";
const app = require("../server");

const server = app.listen(0, async () => {
  const base = `http://127.0.0.1:${server.address().port}`;
  const j = (p, o = {}) => fetch(base + p, { ...o, headers: { "Content-Type": "application/json", ...(o.headers || {}) }, body: o.body && JSON.stringify(o.body) }).then(async (r) => ({ status: r.status, body: await r.json().catch(() => ({})) }));
  let passed = 0;
  const t = async (name, fn) => { try { await fn(); passed++; console.log("  ok  -", name); } catch (e) { console.error("  FAIL -", name, "\n     ", e.message); process.exitCode = 1; } };

  await t("health check", async () => { const r = await j("/api/health"); assert.equal(r.status, 200); assert.equal(r.body.ok, true); });
  await t("contact rejects a bad email", async () => { const r = await j("/api/contact", { method: "POST", body: { email: "nope" } }); assert.equal(r.status, 400); assert.ok(r.body.errors.email); });
  await t("contact accepts a valid message (home form)", async () => { const r = await j("/api/contact", { method: "POST", body: { name: "Ada", email: "ada@example.com", message: "Hello" } }); assert.equal(r.status, 201); });
  await t("contact accepts the full form (first/last name)", async () => { const r = await j("/api/contact", { method: "POST", body: { firstName: "Alan", lastName: "Turing", email: "alan@example.com", company: "Bletchley" } }); assert.equal(r.status, 201); });
  await t("honeypot messages are not stored", async () => { await j("/api/contact", { method: "POST", body: { email: "bot@example.com", website: "spam" } }); const r = await j("/api/admin/messages", { headers: { "x-admin-key": "test-key" } }); assert.equal(r.body.items.length, 2); });
  await t("newsletter rejects bad email", async () => { const r = await j("/api/newsletter", { method: "POST", body: { email: "x" } }); assert.equal(r.status, 400); });
  await t("newsletter subscribes, then de-duplicates", async () => { const a = await j("/api/newsletter", { method: "POST", body: { email: "Sub@Example.com" } }); assert.equal(a.status, 201); const b = await j("/api/newsletter", { method: "POST", body: { email: "sub@example.com" } }); assert.equal(b.status, 200); const l = await j("/api/admin/subscribers", { headers: { "x-admin-key": "test-key" } }); assert.equal(l.body.items.length, 1); });
  await t("admin routes need the key", async () => { const r = await j("/api/admin/messages"); assert.equal(r.status, 401); });
  await t("admin can delete a message", async () => { const l = await j("/api/admin/messages", { headers: { "x-admin-key": "test-key" } }); const id = l.body.items[0].id; const d = await j("/api/admin/messages/" + id, { method: "DELETE", headers: { "x-admin-key": "test-key" } }); assert.equal(d.status, 200); });
  await t("serves the website", async () => { const r = await fetch(base + "/"); assert.equal(r.status, 200); assert.match(await r.text(), /Clover Consultancy/); });

  console.log(`\n${passed} passed`);
  server.close();
  fs.rmSync(process.env.DATA_DIR, { recursive: true, force: true });
});
