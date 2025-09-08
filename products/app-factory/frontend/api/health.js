export default function handler(req, res) {
  res.status(200).json({
    ok: true,
    service: "AiCanFly",
    ts: new Date().toISOString()
  });
}
