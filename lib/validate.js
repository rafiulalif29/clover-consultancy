const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
const clean = (v, max) => (typeof v === "string" ? v.trim().slice(0, max) : "");

exports.validateEmail = (v) => {
  const e = clean(v, 254).toLowerCase();
  return EMAIL_RE.test(e) ? e : null;
};

// Accepts both the short home form (name) and the full contact form (firstName/lastName...).
exports.validateContact = (body) => {
  const b = body && typeof body === "object" ? body : {};
  const errors = {};
  const email = exports.validateEmail(b.email);
  if (!email) errors.email = "Please enter a valid email address.";
  const data = {
    name: clean(b.name || [b.firstName, b.lastName].filter(Boolean).join(" "), 120),
    email,
    phone: clean(b.phone, 40),
    company: clean(b.company, 120),
    companySize: clean(b.companySize, 40),
    location: clean(b.location, 120),
    interest: clean(b.interest, 120),
    message: clean(b.message, 2000),
  };
  return { errors, data };
};
