// Very small in-memory rate limiter: max N requests per window per IP.
module.exports = (max, windowMs) => {
  const hits = new Map();
  return (req, res, next) => {
    const now = Date.now();
    const key = req.ip;
    const recent = (hits.get(key) || []).filter((t) => now - t < windowMs);
    if (recent.length >= max) {
      return res.status(429).json({ ok: false, error: "Too many requests. Please wait a minute and try again." });
    }
    recent.push(now);
    hits.set(key, recent);
    next();
  };
};
