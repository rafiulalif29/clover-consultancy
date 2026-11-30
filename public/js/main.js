/* ==========================================================================
   Clover Consultancy — main.js
   Shared components (header, CTA, FAQ, footer), icon hydration, smart forms,
   newsletter subscription, client-portal session sync, and CMS helpers.
   ========================================================================== */

(function () {
  "use strict";

  /* 1. SITE CONFIG -------------------------------------------------------- */
  var SITE = {
    brand: "Clover Consultancy",
    footerBrand: "Clover Consultancy",
    tagline: "Transforming Businesses, Accelerating Growth",
    email: "hello@cloverconsultancy.com",
    phone: "+880 123 456 789",
    offices: ["Dhaka - Bangladesh", "Dubai - UAE", "Toronto - Canada"],
    copyright: "\u00A9 2026 Clover Consultancy. All rights reserved.",
    nav: [
      { label: "Home", href: "index.html", page: "home" },
      { label: "About us", href: "about.html", page: "about" },
      { label: "Services", href: "services.html", page: "services" },
      { label: "Pricing", href: "pricing.html", page: "pricing" },
      { label: "Case Studies", href: "case-studies.html", page: "case-studies" },
      { label: "Blog", href: "blog.html", page: "blog" }
    ]
  };

  /* 2. ICONS -------------------------------------------------------------- */
  var ICONS = {
    "arrow-up-right": '<path d="M7 17 17 7"/><path d="M7 7h10v10"/>',
    "arrow-right": '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
    "cursor": '<path d="M14 4.1 12 6"/><path d="m5.1 8-2.9-.8"/><path d="m6 12-1.9 2"/><path d="M7.2 2.2 8 5.1"/><path d="M9.037 9.69a.498.498 0 0 1 .653-.653l11 4.5a.5.5 0 0 1-.074.949l-4.349 1.041a1 1 0 0 0-.74.739l-1.04 4.35a.5.5 0 0 1-.95.074z"/>',
    "plus": '<path d="M5 12h14"/><path d="M12 5v14"/>',
    "minus": '<path d="M5 12h14"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "menu": '<path d="M4 6h16"/><path d="M4 12h16"/><path d="M4 18h16"/>',
    "close": '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
    "asterisk": '<path d="M12 6v12"/><path d="M17.196 9 6.804 15"/><path d="m6.804 9 10.392 6"/>',
    "instagram": '<rect width="20" height="20" x="2" y="2" rx="5" ry="5"/><path d="M16 11.37A4 4 0 1 1 12.63 8 4 4 0 0 1 16 11.37z"/><line x1="17.5" x2="17.51" y1="6.5" y2="6.5"/>',
    "facebook": '<path d="M18 2h-3a5 5 0 0 0-5 5v3H7v4h3v8h4v-8h3l1-4h-4V7a1 1 0 0 1 1-1h3z"/>',
    "twitter": '<path d="M22 4s-.7 2.1-2 3.4c1.6 10-9.4 17.3-18 11.6 2.2.1 4.4-.6 6-2C3 15.5.5 9.6 3 5c2.2 2.6 5.6 4.1 9 4-.9-4.2 4-6.6 7-3.8 1.1 0 3-1.2 3-1.2z"/>',
    "linkedin": '<path d="M16 8a6 6 0 0 1 6 6v7h-4v-7a2 2 0 0 0-2-2 2 2 0 0 0-2 2v7h-4v-7a6 6 0 0 1 6-6z"/><rect width="4" height="12" x="2" y="9"/><circle cx="4" cy="4" r="2"/>',
    "phone": '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/>',
    "mail": '<rect width="20" height="16" x="2" y="4" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>',
    "pin": '<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    "briefcase": '<rect width="20" height="14" x="2" y="7" rx="2" ry="2"/><path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"/>',
    "building": '<rect width="16" height="20" x="4" y="2" rx="2"/><path d="M9 22v-4h6v4"/><path d="M8 6h.01M16 6h.01M12 6h.01M12 10h.01M12 14h.01M16 10h.01M16 14h.01M8 10h.01M8 14h.01"/>',
    "user": '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
    "bolt": '<path d="M13 2 3 14h9l-1 8 10-12h-9z"/>',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "target": '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>'
  };

  var FILLED = {
    "c-mark": '<path d="M13 2h6a3 3 0 0 1 3 3v3h-5V7h-4a1 1 0 0 0-1 1v8a1 1 0 0 0 1 1h4v-1h5v3a3 3 0 0 1-3 3h-6a5 5 0 0 1-5-5V7a5 5 0 0 1 5-5z"/>',
    "logo-a": '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="4" fill="#0d0d0d"/>',
    "logo-b": '<path d="M4 4h10a6 6 0 0 1 0 12H8v4H4z"/>',
    "logo-c": '<path d="M12 2 22 8v8l-10 6L2 16V8z"/>',
    "logo-d": '<path d="M3 12a9 9 0 0 1 18 0v9H3z"/>',
    "x-logo": '<path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/>',
    "logo-e": '<path d="M12 2l3 7 7 .6-5.3 4.7 1.7 7.2L12 17.8 5.6 21.5l1.7-7.2L2 9.6 9 9z"/>'
  };

  function icon(name, cls) {
    if (FILLED[name]) {
      return '<svg class="icon filled ' + (cls || "") + '" viewBox="0 0 24 24" aria-hidden="true">' + FILLED[name] + "</svg>";
    }
    var path = ICONS[name];
    if (!path) return "";
    return '<svg class="icon ' + (cls || "") + '" viewBox="0 0 24 24" aria-hidden="true">' + path + "</svg>";
  }

  function hydrateIcons(root) {
    (root || document).querySelectorAll("i[data-i]").forEach(function (el) {
      var span = document.createElement("span");
      span.innerHTML = icon(el.getAttribute("data-i"), el.className);
      var svg = span.firstChild;
      if (svg) el.replaceWith(svg);
    });
  }

  /* 3. COMPONENTS --------------------------------------------------------- */
  var page = document.body.getAttribute("data-page") || "home";
  var activeCustomer = null;

  function headerHTML() {
    var links = SITE.nav.map(function (n) {
      return '<a href="' + n.href + '"' + (n.page === page ? ' class="is-active" aria-current="page"' : "") + ">" + n.label + "</a>";
    }).join("");
    var mobile = SITE.nav.map(function (n) {
      return '<a href="' + n.href + '"' + (n.page === page ? ' class="is-active"' : "") + ">" + n.label + "</a>";
    }).join("");
    return '' +
      '<header class="site-header">' +
        '<nav class="nav" aria-label="Main navigation">' +
          '<a class="brand" href="index.html" aria-label="' + SITE.brand + ' home">' + icon("asterisk") + "<span>" + SITE.brand + "</span></a>" +
          '<div class="nav__links">' + links + "</div>" +
          '<div class="nav__actions">' +
            '<a class="btn btn--black" href="contact.html">Contact Us</a>' +
            '<a class="btn btn--ghost" href="login.html" id="navPortalBtn">Client Login</a>' +
            '<button class="nav__toggle" id="navToggle" aria-label="Open menu" aria-expanded="false">' + icon("menu") + "</button>" +
          "</div>" +
        "</nav>" +
        '<div class="mobile-menu" id="mobileMenu">' + mobile +
          '<a class="btn btn--black" href="contact.html">Contact Us</a>' +
          '<a class="btn btn--grad" href="login.html" id="mobilePortalBtn">Client Login</a>' +
        "</div>" +
      "</header>";
  }

  function ctaHTML() {
    return '' +
      '<section class="cta-wrap"><div class="container"><div class="cta reveal">' +
        "<div>" +
          '<span class="pill">Call To Action</span>' +
          "<h2>Ready to Transform <em>Your Business?</em></h2>" +
          "<p>Stop guessing. Start growing. Schedule a free consultation and discover how strategic guidance can accelerate your success.</p>" +
          '<div class="cta__actions">' +
            '<a class="btn btn--grad" href="contact.html">Schedule Consultation ' + icon("cursor") + "</a>" +
            '<a class="btn btn--white" href="services.html">View Our Services ' + icon("arrow-up-right") + "</a>" +
          "</div>" +
        "</div>" +
        '<div class="cta__img"><img src="assets/img/cta.jpg" alt="Consultant working on a laptop" loading="lazy"></div>' +
      "</div></div></section>";
  }

  var FAQS = [
    ["How long does a typical consulting engagement last?",
      "Engagement length varies based on your specific needs and goals. Most strategic projects run 3\u20136 months, while ongoing advisory relationships continue across multi-year growth cycles. During our initial consultation, we recommend a timeline aligned with your targets."],
    ["How much do your consulting services cost?",
      "Pricing depends on scope, duration, and the level of hands-on implementation support required. We offer fixed-scope sprints and monthly advisory retainers, always with a transparent proposal before work begins."],
    ["What makes Clover Consultancy different?",
      "We don't hand over a slide deck and disappear. Our strategists and digital specialists work beside your team through execution, tracking measurable KPIs every single week."],
    ["How do I track my consultation or project status?",
      "Every client gets access to our Client Portal where you can book sessions, check real-time inquiry status, and read direct advisor notes from your dedicated consultant."],
    ["Do you work with startups or established enterprises?",
      "Both. We partner with high-growth startups, mid-market operators, and global enterprises. Our frameworks scale cleanly from 10-person teams to multi-region organizations."],
    ["What happens during the free consultation?",
      "In 30 minutes we review your current bottlenecks, growth targets, and team structure, and outline concrete next steps with zero obligation."],
    ["Do you sign non-disclosure agreements?",
      "Yes. Mutual NDAs are signed prior to any confidential discovery or operational data review."]
  ];

  function faqHTML() {
    var items = FAQS.map(function (f, i) {
      return '<div class="faq-item' + (i === 0 ? " is-open" : "") + '">' +
        '<button class="faq-q" aria-expanded="' + (i === 0) + '" aria-controls="faq-a-' + i + '">' +
          "<span>" + f[0] + '</span><span class="toggle">' + icon("plus", "plus") + icon("minus", "minus") + "</span>" +
        "</button>" +
        '<div class="faq-a" id="faq-a-' + i + '"><div><p>' + f[1] + "</p></div></div>" +
      "</div>";
    }).join("");
    return '' +
      '<div class="faq-grid reveal">' +
        '<div class="faq-left">' +
          '<div class="faq-photo"><img src="assets/img/faq.jpg" alt="Consultant working at a laptop" loading="lazy"></div>' +
          '<div class="faq-ask">' +
            '<div class="faq-ask__top">' +
              '<span class="avatar-stack"><img src="assets/img/av-8.jpg" alt=""><img src="assets/img/av-6.jpg" alt=""><img src="assets/img/av-7.jpg" alt=""><img src="assets/img/av-3.jpg" alt=""></span>' +
              '<a href="contact.html">Ask a Question ' + icon("arrow-up-right") + "</a>" +
            "</div>" +
            '<div class="faq-ask__tags"><span>Pricing &amp; Plans</span><span>General Question</span><span>Support Team</span></div>' +
          "</div>" +
        "</div>" +
        '<div class="faq-list">' + items + "</div>" +
      "</div>";
  }

  function footerHTML() {
    var quick = SITE.nav.map(function (n) { return '<li><a href="' + n.href + '">' + n.label.replace("About us", "About") + "</a></li>"; }).join("") +
      '<li><a href="login.html">Client Portal</a></li>' +
      '<li><a href="admin.html">Admin Panel</a></li>';
    var offices = SITE.offices.map(function (o) { return "<li>" + o + "</li>"; }).join("");
    return '' +
      '<footer class="site-footer"><div class="container">' +
        '<div class="footer-grid">' +
          "<div>" +
            '<a class="footer-brand" href="index.html">' + icon("c-mark") + "<span>" + SITE.footerBrand + "</span></a>" +
            '<p class="footer-tag">' + SITE.tagline + "</p>" +
            '<form class="footer-sub" id="newsletter" novalidate>' +
              '<label class="sr-only" for="nl-email">Email address</label>' +
              '<input id="nl-email" type="email" placeholder="Enter your email" autocomplete="email">' +
              '<button type="submit" aria-label="Subscribe">' + icon("arrow-right") + "</button>" +
            "</form>" +
            '<div class="footer-msg" id="nlMsg" role="status"></div>' +
          "</div>" +
          '<div class="footer-col"><h5>Quick Links</h5><ul>' + quick + "</ul></div>" +
          '<div class="footer-col"><h5>Contact Us</h5><ul><li><a href="mailto:' + SITE.email + '">' + SITE.email + "</a></li><li>" + SITE.phone + '</li><li><a href="contact.html">Book Free Call</a></li></ul></div>' +
          '<div class="footer-col"><h5>Our Offices</h5><ul>' + offices + "</ul></div>" +
        "</div>" +
        '<div class="footer-bottom">' +
          "<span>" + SITE.copyright + "</span>" +
          '<div class="footer-socials">' +
            '<a href="https://www.facebook.com" target="_blank" rel="noopener noreferrer" aria-label="Facebook">' + icon("facebook") + "</a>" +
            '<a href="https://x.com" target="_blank" rel="noopener noreferrer" aria-label="X (Twitter)">' + icon("twitter") + "</a>" +
            '<a href="https://www.instagram.com" target="_blank" rel="noopener noreferrer" aria-label="Instagram">' + icon("instagram") + "</a>" +
            '<a href="https://www.linkedin.com" target="_blank" rel="noopener noreferrer" aria-label="LinkedIn">' + icon("linkedin") + "</a>" +
          "</div>" +
        "</div>" +
      "</div></footer>";
  }

  var COMPONENTS = { header: headerHTML, cta: ctaHTML, faq: faqHTML, footer: footerHTML };

  function injectComponents() {
    document.querySelectorAll("[data-component]").forEach(function (el) {
      var fn = COMPONENTS[el.getAttribute("data-component")];
      if (fn) el.outerHTML = fn();
    });
    hydrateIcons(document);
  }

  /* 4. BEHAVIOUR ---------------------------------------------------------- */
  function initMobileMenu() {
    var btn = document.getElementById("navToggle");
    var menu = document.getElementById("mobileMenu");
    if (!btn || !menu) return;
    btn.addEventListener("click", function () {
      var open = menu.classList.toggle("open");
      btn.setAttribute("aria-expanded", open);
      btn.innerHTML = icon(open ? "close" : "menu");
    });
    menu.addEventListener("click", function (e) {
      if (e.target.closest("a")) { menu.classList.remove("open"); btn.setAttribute("aria-expanded", "false"); btn.innerHTML = icon("menu"); }
    });
  }

  function initFAQ() {
    document.querySelectorAll(".faq-list").forEach(function (list) {
      list.addEventListener("click", function (e) {
        var q = e.target.closest(".faq-q");
        if (!q) return;
        var item = q.parentElement;
        var wasOpen = item.classList.contains("is-open");
        list.querySelectorAll(".faq-item").forEach(function (i) {
          i.classList.remove("is-open");
          i.querySelector(".faq-q").setAttribute("aria-expanded", "false");
        });
        if (!wasOpen) { item.classList.add("is-open"); q.setAttribute("aria-expanded", "true"); }
      });
    });
  }

  function initSteps() {
    var steps = document.querySelectorAll(".step");
    if (!steps.length) return;
    function activate(step) {
      steps.forEach(function (s) { s.classList.toggle("is-active", s === step); s.setAttribute("aria-expanded", s === step); });
    }
    steps.forEach(function (s) {
      s.addEventListener("click", function () { activate(s); });
      s.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); activate(s); } });
    });
  }

  var EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
  var API_BASE = location.protocol === "file:" ? "http://localhost:3000" : "";

  function postJSON(path, payload) {
    var headers = { "Content-Type": "application/json" };
    var token = sessionStorage.getItem("clover_customer_token");
    if (token) headers["Authorization"] = "Bearer " + token;
    return fetch(API_BASE + path, {
      method: "POST",
      credentials: "include",
      headers: headers,
      body: JSON.stringify(payload)
    }).then(function (res) {
      return res.json().catch(function () { return {}; }).then(function (body) { return { ok: res.ok, body: body }; });
    });
  }

  function prefillFromCustomer(c) {
    if (!c) return;
    var parts = (c.name || "").trim().split(/\s+/);
    var first = parts[0] || "";
    var last = parts.slice(1).join(" ");
    var map = {
      name: c.name,
      firstName: first,
      lastName: last,
      email: c.email,
      phone: c.phone,
      company: c.company,
      companySize: c.companySize,
      location: c.location
    };
    Object.keys(map).forEach(function (fieldName) {
      if (!map[fieldName]) return;
      document.querySelectorAll('form[data-validate] [name="' + fieldName + '"]').forEach(function (el) {
        if (!el.value) el.value = map[fieldName];
      });
    });
  }

  function prefillSelectFromParam(paramName, selectName) {
    var val = new URLSearchParams(location.search).get(paramName);
    if (!val) return;
    var sel = document.querySelector('form[data-validate] select[name="' + selectName + '"]');
    if (!sel) return;
    for (var i = 0; i < sel.options.length; i++) {
      if (sel.options[i].text.toLowerCase() === val.toLowerCase() || sel.options[i].value.toLowerCase() === val.toLowerCase()) {
        sel.selectedIndex = i;
        return;
      }
    }
    var opt = document.createElement("option");
    opt.value = val;
    opt.textContent = val;
    opt.selected = true;
    sel.appendChild(opt);
  }

  var PLAN_PRICES = {
    "growth sprint": 1950,
    "growth sprint (monthly)": 1950,
    "growth sprint ($1,950/mo)": 1950,
    "growth sprint (quarterly)": 1650,
    "scale partner": 4800,
    "scale partner (monthly)": 4800,
    "scale partner ($4,800/mo)": 4800,
    "scale partner (quarterly)": 4080,
    "enterprise advisory": 9500,
    "enterprise advisory (monthly)": 9500,
    "enterprise advisory ($9,500+/mo)": 9500,
    "enterprise advisory (quarterly)": 8075,
    "custom project sprint": 0
  };
  var PAYMENT_METHODS = [
    "bKash",
    "Nagad",
    "Rocket",
    "Card (Visa/Mastercard)",
    "Bank Transfer",
    "Cash"
  ];

  var livePlans = [];

  function planPrice(name) {
    var key = (name || "").trim().toLowerCase();
    if (!key) return 0;
    var isQ = key.indexOf("(quarterly)") !== -1;
    for (var i = 0; i < livePlans.length; i++) {
      var pname = (livePlans[i].name || "").trim().toLowerCase();
      if (key === pname || key.indexOf(pname + " (") === 0) {
        return isQ && livePlans[i].quarterlyPrice > 0 ? Number(livePlans[i].quarterlyPrice) : Number(livePlans[i].monthlyPrice || 0);
      }
    }
    if (Object.prototype.hasOwnProperty.call(PLAN_PRICES, key)) return PLAN_PRICES[key];
    if (key.indexOf("growth sprint (quarterly)") === 0) return 1650;
    if (key.indexOf("growth sprint") === 0) return 1950;
    if (key.indexOf("scale partner (quarterly)") === 0) return 4080;
    if (key.indexOf("scale partner") === 0) return 4800;
    if (key.indexOf("enterprise advisory (quarterly)") === 0) return 8075;
    if (key.indexOf("enterprise advisory") === 0) return 9500;
    return 0;
  }

  function formatUSD(val) {
    var n = Number(val || 0);
    return "$" + n.toLocaleString(undefined, { minimumFractionDigits: n % 1 ? 2 : 0, maximumFractionDigits: 2 });
  }

  function populatePlanSelect(sel, plans) {
    if (!sel || !plans || !plans.length) return;
    var currentVal = sel.value;
    var firstOpt = sel.options[0] ? sel.options[0].cloneNode(true) : null;
    sel.textContent = "";
    if (firstOpt) sel.appendChild(firstOpt);
    plans.forEach(function (pl) {
      var o = document.createElement("option");
      var priceTxt = pl.monthlyPrice > 0 ? " (" + formatUSD(pl.monthlyPrice) + (pl.priceSuffix || "") + "/mo)" : "";
      o.value = pl.name;
      o.textContent = pl.name + priceTxt;
      sel.appendChild(o);
    });
    var custom = document.createElement("option");
    custom.value = "Custom Project Sprint";
    custom.textContent = "Custom Project Sprint";
    sel.appendChild(custom);
    if (currentVal) {
      var targetLow = currentVal.toLowerCase();
      for (var i = 0; i < sel.options.length; i++) {
        var ov = sel.options[i].value.toLowerCase();
        var ot = sel.options[i].text.toLowerCase();
        if (ov === targetLow || ot === targetLow || targetLow.indexOf(ov + " (") === 0) {
          sel.selectedIndex = i;
          return;
        }
      }
      var extra = document.createElement("option");
      extra.value = currentVal;
      extra.textContent = currentVal;
      extra.selected = true;
      sel.appendChild(extra);
    }
  }

  function renderPricingCards(grid, plans, mode) {
    if (!grid || !plans || !plans.length) return;
    var isQ = mode === "quarterly";
    grid.textContent = "";
    plans.forEach(function (pl) {
      var art = document.createElement("article");
      art.className = "pricing-card" + (pl.isFeatured ? " pricing-card--featured" : "");

      var head = document.createElement("div");
      head.className = "pricing-card__head";
      var h3 = document.createElement("h3");
      h3.textContent = pl.name;
      head.appendChild(h3);
      if (pl.badge) {
        var badge = document.createElement("span");
        badge.className = pl.isFeatured ? "pricing-badge" : "tag";
        badge.textContent = pl.badge;
        head.appendChild(badge);
      }

      var desc = document.createElement("p");
      desc.className = "pricing-card__desc";
      desc.textContent = pl.description;

      var priceWrap = document.createElement("div");
      priceWrap.className = "pricing-price";
      var strong = document.createElement("strong");
      var amt = isQ && pl.quarterlyPrice > 0 ? pl.quarterlyPrice : pl.monthlyPrice;
      strong.textContent = amt > 0 ? formatUSD(amt) + (pl.priceSuffix || "") : "Custom";
      var unit = document.createElement("span");
      unit.textContent = amt > 0 ? (isQ ? "/ month (billed quarterly)" : "/ month") : "tailored scope";
      priceWrap.appendChild(strong);
      priceWrap.appendChild(unit);

      var ul = document.createElement("ul");
      ul.className = "check-list";
      (pl.features || []).forEach(function (f) {
        var li = document.createElement("li");
        var ico = document.createElement("span");
        ico.className = "ico";
        ico.innerHTML = icon("check");
        li.appendChild(ico);
        li.appendChild(document.createTextNode(f));
        ul.appendChild(li);
      });

      var foot = document.createElement("div");
      foot.className = "pricing-card__foot";
      var cta = document.createElement("a");
      cta.className = "btn btn--lg " + (pl.isFeatured ? "btn--grad" : (pl.priceSuffix === "+" ? "btn--dark" : "btn--white"));
      cta.href = "contact.html?plan=" + encodeURIComponent(pl.name + (mode ? (isQ ? " (Quarterly)" : " (Monthly)") : ""));
      cta.textContent = (pl.isFeatured ? "Start " : "Choose ") + pl.name + " ";
      cta.insertAdjacentHTML("beforeend", icon(pl.isFeatured ? "cursor" : "arrow-up-right"));
      foot.appendChild(cta);

      art.appendChild(head);
      art.appendChild(desc);
      art.appendChild(priceWrap);
      art.appendChild(ul);
      art.appendChild(foot);
      grid.appendChild(art);
    });
  }

  function loadPlansCatalog() {
    return fetch(API_BASE + "/api/content/plans")
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (res) {
        if (!res || !res.items) return [];
        livePlans = res.items;
        window.Clover.plans = livePlans;
        document.querySelectorAll("select[data-dynamic-plans]").forEach(function (sel) {
          populatePlanSelect(sel, livePlans);
          prefillSelectFromParam("plan", "plan");
          sel.dispatchEvent(new Event("change"));
        });
        return livePlans;
      })
      .catch(function () { return []; });
  }

  function initPlanBillingWidget(form) {
    var box = form.querySelector("[data-billing-preview]");
    var planSel = form.querySelector('select[name="plan"]');
    if (!box || !planSel) return;
    var methodSel = box.querySelector('select[name="paymentMethod"]');
    var paidInput = box.querySelector('input[name="paidAmount"]');
    var acctWrap = box.querySelector("[data-pay-acct-wrap]");
    var acctLabel = box.querySelector("[data-pay-acct-label]");
    var acctInput = box.querySelector('input[name="paymentAccount"]');
    var refInput = box.querySelector('input[name="paymentRef"]');
    var totalEl = box.querySelector("[data-bill-total]");
    var paidEl = box.querySelector("[data-bill-paid]");
    var dueEl = box.querySelector("[data-bill-due]");
    var fieldsWrap = box.querySelector("[data-pay-fields]");

    function syncAccountField(method, total, isPayLater) {
      if (!acctWrap || !acctInput) return;
      var mLow = (method || "").toLowerCase();
      if (isPayLater || total <= 0) {
        acctWrap.hidden = true;
        acctInput.disabled = true;
        acctInput.value = "";
        return;
      }
      acctWrap.hidden = false;
      acctInput.disabled = false;
      if (mLow === "bkash" || mLow === "nagad" || mLow === "rocket") {
        if (acctLabel) acctLabel.textContent = method + " Mobile Number*";
        acctInput.type = "tel";
        acctInput.placeholder = "01XXXXXXXXX";
      } else if (mLow.indexOf("card") === 0) {
        if (acctLabel) acctLabel.textContent = "Card Number*";
        acctInput.type = "text";
        acctInput.placeholder = "XXXX XXXX XXXX XXXX";
      } else {
        if (acctLabel) acctLabel.textContent = "Account / Note (optional)";
        acctInput.type = "text";
        acctInput.placeholder = "Optional account info";
      }
    }

    function sync() {
      var plan = planSel.value.trim();
      var total = planPrice(plan);
      if (!plan) {
        box.hidden = true;
        if (paidInput) paidInput.value = "";
        return;
      }
      box.hidden = false;
      var method = methodSel ? methodSel.value : "Pay Later";
      var isPayLater = !method || method === "Pay Later";
      if (fieldsWrap) fieldsWrap.hidden = total <= 0;
      if (paidInput) {
        paidInput.disabled = isPayLater || total <= 0;
        if (isPayLater || total <= 0) {
          paidInput.value = "0";
        } else if (paidInput.value === "" || Number(paidInput.value) === 0) {
          paidInput.value = String(total);
        }
        if (total > 0 && Number(paidInput.value) > total) {
          paidInput.value = String(total);
        }
      }
      if (refInput) refInput.disabled = isPayLater || total <= 0;
      syncAccountField(method, total, isPayLater);

      var paid = isPayLater ? 0 : Math.max(0, Math.min(total || 0, Number(paidInput && paidInput.value) || 0));
      var due = Math.max(0, total - paid);
      if (totalEl) totalEl.textContent = total > 0 ? formatUSD(total) : "Custom Quote";
      if (paidEl) paidEl.textContent = formatUSD(paid);
      if (dueEl) dueEl.textContent = total > 0 ? formatUSD(due) : "Quoted after review";
    }

    planSel.addEventListener("change", function () {
      if (paidInput && methodSel && methodSel.value !== "Pay Later") {
        var t = planPrice(planSel.value);
        paidInput.value = t > 0 ? String(t) : "0";
      }
      sync();
    });
    if (methodSel) methodSel.addEventListener("change", sync);
    if (paidInput) paidInput.addEventListener("input", sync);
    sync();
  }

  function prefillServiceFromQuery() {
    prefillSelectFromParam("service", "interest");
    prefillSelectFromParam("plan", "plan");
  }

  function syncPortalNav() {
    var desk = document.getElementById("navPortalBtn");
    var mob = document.getElementById("mobilePortalBtn");
    var headers = {};
    var token = sessionStorage.getItem("clover_customer_token");
    if (token) headers["Authorization"] = "Bearer " + token;
    fetch(API_BASE + "/api/customer/me", { credentials: "include", headers: headers })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (data) {
        if (!data || !data.customer) return;
        activeCustomer = data.customer;
        prefillFromCustomer(activeCustomer);
        var first = (activeCustomer.name || "Client").split(" ")[0];
        if (desk) {
          desk.href = "dashboard.html";
          desk.textContent = first + " \u2022 Dashboard";
          desk.className = "btn btn--grad";
        }
        if (mob) {
          mob.href = "dashboard.html";
          mob.textContent = "My Dashboard";
        }
      })
      .catch(function () {});
  }

  function initForms() {
    prefillServiceFromQuery();
    document.querySelectorAll("form[data-validate]").forEach(function (form) {
      initPlanBillingWidget(form);
      var status = form.querySelector(".form-status");
      form.addEventListener("submit", function (e) {
        e.preventDefault();
        var ok = true;
        form.querySelectorAll("[data-required]").forEach(function (input) {
          var field = input.closest(".field");
          var v = input.value.trim();
          var bad = !v || (input.type === "email" && !EMAIL_RE.test(v));
          field.classList.toggle("has-error", bad);
          if (bad) ok = false;
        });
        if (!ok) { if (status) status.classList.remove("show"); return; }
        var data = {};
        new FormData(form).forEach(function (v, k) { data[k] = v; });
        var btn = form.querySelector("button[type=submit]");
        var label = btn.textContent;
        btn.disabled = true; btn.textContent = "Sending\u2026";
        function show(text, isError, showPortalLink) {
          if (!status) return;
          status.textContent = text;
          if (!isError && showPortalLink) {
            status.appendChild(document.createTextNode(" "));
            var link = document.createElement("a");
            link.href = activeCustomer ? "dashboard.html" : "login.html?tab=register";
            link.style.textDecoration = "underline";
            link.style.fontWeight = "600";
            link.textContent = activeCustomer ? "Track in Client Dashboard \u2192" : "Track via Client Portal \u2192";
            status.appendChild(link);
          }
          status.classList.toggle("error", !!isError);
          status.classList.add("show");
        }
        postJSON("/api/contact", data).then(function (r) {
          if (r.ok) {
            show(r.body.message || "Thanks! Your message has been received.", false, true);
            form.reset();
            var bp = form.querySelector("[data-billing-preview]");
            if (bp) bp.hidden = true;
            if (typeof BroadcastChannel === "function") {
              try { new BroadcastChannel("clover_realtime").postMessage({ type: "sync" }); } catch (_) {}
            }
          }
          else { show((r.body.errors && (r.body.errors.email || r.body.errors.paymentAccount || r.body.errors.paymentMethod || r.body.errors.paidAmount)) || r.body.error || "Sorry, something went wrong. Please try again.", true, false); }
        }).catch(function () {
          show("Couldn\u2019t reach the server. Start the backend server and try again.", true, false);
        }).then(function () { btn.disabled = false; btn.textContent = label; });
      });
      form.addEventListener("input", function (e) {
        var f = e.target.closest(".field"); if (f) f.classList.remove("has-error");
      });
    });
  }

  function initNewsletter() {
    var form = document.getElementById("newsletter");
    var msg = document.getElementById("nlMsg");
    if (!form) return;
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var input = document.getElementById("nl-email");
      var email = input.value.trim();
      function say(text, ok) { msg.style.color = ok ? "#b5f0b1" : "#ffb4ad"; msg.textContent = text; }
      if (!EMAIL_RE.test(email)) { say("Please enter a valid email address.", false); return; }
      postJSON("/api/newsletter", { email: email }).then(function (r) {
        say(r.body.message || (r.ok ? "Thanks for subscribing!" : "Please try again."), r.ok);
        if (r.ok) {
          input.value = "";
          if (typeof BroadcastChannel === "function") {
            try { new BroadcastChannel("clover_realtime").postMessage({ type: "sync" }); } catch (_) {}
          }
        }
      }).catch(function () { say("Couldn\u2019t reach the server. Is it running?", false); });
    });
  }

  function initReveal() {
    var targets = document.querySelectorAll(
      ".section-head, .overview, .service-row, .case-card, .steps, .testi-grid, .blog-card, .bento, .brands, .feature-cards, .team-card, .contact-split, .info-row, .info-cards, .stat-tiles, .about-photos, .detail-hero-img, .sd-img, .post-layout, .sd-layout, .img-pair, .pricing-grid"
    );
    targets.forEach(function (t) { t.classList.add("reveal"); });
    var all = document.querySelectorAll(".reveal");
    if (!("IntersectionObserver" in window)) { all.forEach(function (t) { t.classList.add("in"); }); return; }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); } });
    }, { threshold: 0.08, rootMargin: "0px 0px -40px 0px" });
    all.forEach(function (t) { io.observe(t); });
  }

  window.Clover = {
    apiBase: API_BASE,
    icon: icon,
    hydrateIcons: hydrateIcons,
    planPrice: planPrice,
    formatUSD: formatUSD,
    paymentMethods: PAYMENT_METHODS,
    plans: livePlans,
    loadPlansCatalog: loadPlansCatalog,
    renderPricingCards: renderPricingCards
  };

  function init() {
    document.documentElement.classList.remove("no-js");
    injectComponents();
    syncPortalNav();
    initMobileMenu();
    initFAQ();
    initSteps();
    initForms();
    initNewsletter();
    initReveal();
    loadPlansCatalog();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
