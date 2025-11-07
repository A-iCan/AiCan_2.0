import request from "supertest";
import app from "../src/app.js";

const sample = ["AS","KS","QS","JS","10S","9H","8D","7C","6S","5H","4D","3C","2S"];

describe("BSX API", () => {
  it("arrange: returns candidates", async () => {
    const r = await request(app).post("/api/v1/arrange").send({ cards: sample, k: 3, rolloutBudget: 0 });
    expect(r.status).toBe(200);
    expect(r.body.candidates.length).toBeGreaterThan(0);
  });

  it("simulate: returns EV", async () => {
    const front = ["AS","KS","QS"]; const middle = ["JS","10S","9H","8D","7C"]; const back = ["6S","5H","4D","3C","2S"];
    const r = await request(app).post("/api/v1/simulate").send({ cards: sample, front, middle, back, rolloutBudget: 200 });
    expect(r.status).toBe(200);
    expect(r.body.result).toHaveProperty("ev");
  });

  it("validates 13 unique cards", async () => {
    const bad = [...sample.slice(0,12), "AS"];
    const r = await request(app).post("/api/v1/arrange").send({ cards: bad });
    expect(r.status).toBe(400);
  });
});

