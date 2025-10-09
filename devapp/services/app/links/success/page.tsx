export default function Success() {
  if (typeof window !== "undefined") {
    const id = new URLSearchParams(window.location.search).get("order_id");
    if (id) localStorage.setItem("last_order_id", id);
  }
  return (
    <main style={{maxWidth:720,margin:"40px auto",padding:"0 16px"}}>
      <h1>✅ Booking successful</h1>
      <p>We received your order from Duffel Links.</p>
      <p><strong>Order ID:</strong> {typeof window!=="undefined" ? new URLSearchParams(window.location.search).get("order_id") : "…"}</p>
      <p>Keep this ID handy; we'll use it to fetch your PNR and details.</p>
    </main>
  );
}