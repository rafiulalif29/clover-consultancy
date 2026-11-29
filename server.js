/* ==========================================================================
   Clover Consultancy — backend (Node.js + Express)

   Serves the static website from /public and provides a small JSON API:
     POST /api/contact               save a contact-form message
     POST /api/newsletter            save a newsletter sign-up
     GET  /api/admin/messages        list messages     (needs admin key)
     GET  /api/admin/subscribers     list subscribers  (needs admin key)
     DELETE /api/admin/messages/:id  delete a message  (needs admin key)
     GET  /api/health                simple status check

   Data is stored in data/db.json (a plain JSON file, no database to install).
   ========================================================================== */
const express = require("express");
const path = require("path");
const store = require("./lib/store");
const { validateContact, validateEmail } = require("./lib/validate");
const rateLimit = require("./lib/rateLimit");

const app = express();
const PORT = process.env.PORT || 3000;
const ADMIN_KEY = process.env.ADMIN_KEY || "change-me";
const LIMIT = Number(process.env.RATE_LIMIT_MAX) || 5; // requests per minute per IP

app.disable("x-powered-by");
app.use(express.json({ limit: "20kb" }));

// Allow the pages to call the API even when opened from file:// during development.
app.use((req, res, next) => {
  res.set("Access-Control-Allow-Origin", "*");
  res.set("Access-Control-Allow-Headers", "Content-Type, x-admin-key");
  res.set("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS");
  if (req.method === "OPTIONS") return res.sendStatus(204);
  next();
});

// ---- public API ---------------------------------------------------------
app.get("/api/health", (req, res) => res.json({ ok: true, time: new Date().toISOString() }));

app.post("/api/contact", rateLimit(LIMIT, 60_000), (req, res) => {
  const { errors, data } = validateContact(req.body);
  if (Object.keys(errors).length) return res.status(400).json({ ok: false, errors });
  // Honeypot: bots fill hidden fields. Pretend success, store nothing.
  if (req.body && req.body.website) return res.json({ ok: true, message: "Thanks! Your message has been received." });
  const saved = store.addMessage(data);
  console.log(`[contact] new message #${saved.id} from ${saved.email}`);
  res.status(201).json({ ok: true, message: "Thanks! Your message has been received. We'll be in touch within one business day." });
});

app.post("/api/newsletter", rateLimit(LIMIT, 60_000), (req, res) => {
  const email = validateEmail(req.body && req.body.email);
  if (!email) return res.status(400).json({ ok: false, errors: { email: "Please enter a valid email address." } });
  const { added } = store.addSubscriber(email);
  res.status(added ? 201 : 200).json({ ok: true, message: added ? "Thanks for subscribing!" : "You're already subscribed. Thanks!" });
});

// ---- admin API ----------------------------------------------------------
function requireAdmin(req, res, next) {
  if (req.get("x-admin-key") !== ADMIN_KEY) return res.status(401).json({ ok: false, error: "Invalid admin key." });
  next();
}
app.get("/api/admin/messages", requireAdmin, (req, res) => res.json({ ok: true, items: store.listMessages() }));
app.get("/api/admin/subscribers", requireAdmin, (req, res) => res.json({ ok: true, items: store.listSubscribers() }));
app.delete("/api/admin/messages/:id", requireAdmin, (req, res) => {
  const removed = store.deleteMessage(Number(req.params.id));
  res.status(removed ? 200 : 404).json({ ok: removed });
});

app.use("/api", (req, res) => res.status(404).json({ ok: false, error: "Not found." }));

// ---- static website -----------------------------------------------------
app.use(express.static(path.join(__dirname, "public"), { extensions: ["html"] }));

// ---- error handling -----------------------------------------------------
app.use((err, req, res, next) => {
  if (err.type === "entity.parse.failed") return res.status(400).json({ ok: false, error: "Invalid JSON." });
  console.error(err);
  res.status(500).json({ ok: false, error: "Something went wrong on the server." });
});

if (require.main === module) {
  app.listen(PORT, () => {
    console.log(`Clover Consultancy running at http://localhost:${PORT}`);
    console.log(`Admin page:            http://localhost:${PORT}/admin.html`);
    if (ADMIN_KEY === "change-me") console.log("Warning: using the default ADMIN_KEY. Set ADMIN_KEY in the environment.");
  });
}
module.exports = app;
