import request from "supertest";
import app from "../src/api/app";

describe("BSX API", () => {
  const K = process.env.BSX_API_KEY?.split(",")[0] || "dev";

  it("arrange → 200 with valid 13 cards", async () => {
    const body = { cards: ["AS","KD","QH","JC","TC","9S","9D","8H","7C","6C","5S","4D","3H"], players: 4 };
    const res = await request(app).post("/api/v1/arrange").set("x-api-key", K).send(body);
    expect(res.status).toBe(200);
    expect(Array.isArray(res.body)).toBe(true);
    if (res.body.length > 0) {
      expect(res.body[0]).toHaveProperty("ev_units");
      expect(res.body[0]).toHaveProperty("foul_risk_pct");
    }
  });

  it("arrange rejects invalid card count", async () => {
    const body = { cards: ["AS","KD"], players: 4 };
    const res = await request(app).post("/api/v1/arrange").set("x-api-key", K).send(body);
    expect(res.status).toBe(400);
  });

  it("simulate returns EV stats", async () => {
    const arrangement = {
      front: { cards: ["AS","KD","QH"] },
      middle: { cards: ["JC","TC","9S","9D","8H"] },
      back: { cards: ["7C","6C","5S","4D","3H"] }
    };
    const body = { arrangement, rollouts: 500, players: 4 };
    const res = await request(app).post("/api/v1/simulate").set("x-api-key", K).send(body);
    expect(res.status).toBe(200);
    expect(res.body).toHaveProperty("ev_units");
    expect(res.body).toHaveProperty("ev_ci_95");
    expect(res.body).toHaveProperty("variance");
  });

  it("opponent GET returns profile", async () => {
    const res = await request(app).get("/api/v1/opponent/default").set("x-api-key", K);
    expect(res.status).toBe(200);
    expect(res.body).toHaveProperty("id");
    expect(res.body).toHaveProperty("prior");
  });

  it("opponent POST updates profile", async () => {
    const body = { id: "test", prior: "tight", strong_front_propensity: 0.7 };
    const res = await request(app).post("/api/v1/opponent/update").set("x-api-key", K).send(body);
    expect(res.status).toBe(200);
    expect(res.body).toHaveProperty("id", "test");
    expect(res.body).toHaveProperty("prior", "tight");
  });
});

