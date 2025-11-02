const express = require("express");
const helmet  = require("helmet");
const morgan  = require("morgan");
const Stripe  = require("stripe");
const cors    = require("cors");
const { customAlphabet } = require("nanoid");

const nanoid = customAlphabet("ABCDEFGHJKLMNPQRSTUVWXYZ23456789", 16);
const STRIPE_KEY = process.env.STRIPE_SECRET_KEY || "";
const stripe = STRIPE_KEY ? new Stripe(STRIPE_KEY, { apiVersion: "2023-10-16" }) : null;

const app = express();
app.disable("x-powered-by");
app.use(helmet({ contentSecurityPolicy: false }));
app.use(cors({ origin: false }));
app.use(express.json({ limit: "256kb" }));
app.use(morgan("combined", { skip: (_req, res) => res.statusCode < 400 }));

app.use((req, res, next) => { req.setTimeout(8000, () => res.status(504).json({ ok:false, error:"timeout" })); next(); });

const PORT = Number(process.env.AICANFLY_PORT || 3090);
const BIND = process.env.AICANFLY_BIND || "127.0.0.1";

app.get("/health", (_req, res) => res.json({ ok: true, service: "AiCanFly", ts: new Date().toISOString() }));

app.post("/purchase", async (req, res) => {
  try {
    if (!stripe) return res.status(500).json({ ok:false, error:"stripe_not_configured" });
    const { amount_cents, currency="usd", email, description="AiCan Fly booking", idempotency_key } = req.body || {};
    if (!email || !Number.isInteger(amount_cents)) return res.status(400).json({ ok:false, error:"invalid_input" });

    const whitelist = new Set(["usd","eur","gbp","vnd","jpy"]);
    if (!whitelist.has(String(currency).toLowerCase())) return res.status(400).json({ ok:false, error:"unsupported_currency" });

    const amt  = Math.min(Math.max(amount_cents, 100), 20_000_000);
    const idem = idempotency_key || ("aican_" + nanoid());

    const pi = await stripe.paymentIntents.create({
      amount: amt,
      currency: currency.toLowerCase(),
      receipt_email: email,
      description,
      payment_method: STRIPE_KEY.startsWith("sk_test_") ? "pm_card_visa" : undefined,
      confirm: STRIPE_KEY.startsWith("sk_test_"),
      automatic_payment_methods: STRIPE_KEY.startsWith("sk_test_") ? { enabled: false } : { enabled: true }
    }, { idempotencyKey: idem });

    return res.json({ ok:true, orderId:"AICAN-"+pi.id, status:pi.status, amount_cents:pi.amount, currency:pi.currency });
  } catch (err) {
    const code = err?.raw?.code || err?.code || "purchase_error";
    const msg  = err?.raw?.message || err?.message || "error";
    return res.status(400).json({ ok:false, error: code, message: msg });
  }
});

app.use((_e, _q, r, _n) => r.status(500).json({ ok:false, error:"server_error" }));

app.listen(PORT, BIND, () => console.log(`AiCanFly listening on http://${BIND}:${PORT}`));
