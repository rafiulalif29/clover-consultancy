// Tiny JSON-file "database". Fine for a course project; swap for SQLite/Postgres in production.
const fs = require("fs");
const path = require("path");
const DIR = process.env.DATA_DIR || path.join(__dirname, "..", "data");
const FILE = path.join(DIR, "db.json");

function load() {
  try { return JSON.parse(fs.readFileSync(FILE, "utf8")); }
  catch { return { nextId: 1, messages: [], subscribers: [] }; }
}
function save(db) {
  fs.mkdirSync(DIR, { recursive: true });
  const tmp = FILE + ".tmp";
  fs.writeFileSync(tmp, JSON.stringify(db, null, 2));
  fs.renameSync(tmp, FILE); // atomic replace, avoids half-written files
}

exports.addMessage = (data) => {
  const db = load();
  const msg = { id: db.nextId++, ...data, createdAt: new Date().toISOString() };
  db.messages.push(msg);
  save(db);
  return msg;
};
exports.listMessages = () => load().messages.slice().reverse();
exports.deleteMessage = (id) => {
  const db = load();
  const n = db.messages.length;
  db.messages = db.messages.filter((m) => m.id !== id);
  if (db.messages.length === n) return false;
  save(db);
  return true;
};
exports.addSubscriber = (email) => {
  const db = load();
  if (db.subscribers.some((s) => s.email === email)) return { added: false };
  db.subscribers.push({ email, createdAt: new Date().toISOString() });
  save(db);
  return { added: true };
};
exports.listSubscribers = () => load().subscribers.slice().reverse();
