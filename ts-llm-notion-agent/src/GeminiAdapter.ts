import { GoogleGenerativeAI } from "@google/generative-ai";

export class GeminiAdapter {
  private genAI: GoogleGenerativeAI;

  constructor(apiKey: string) {
    this.genAI = new GoogleGenerativeAI(apiKey);
  }

  async getCardArrangementAdvice(cards: string[]): Promise<any> {
    const model = this.genAI.getGenerativeModel({ model: "gemini-pro" });

    const prompt = `You are an expert Binh Xap Xam player. Given the following 13 cards, arrange them into the best possible front, middle, and back hands.
    Cards: ${cards.join(", ")}

    Return the arrangement in JSON format, like this:
    {
      "front": ["card1", "card2", "card3"],
      "middle": ["card4", "card5", "card6", "card7", "card8"],
      "back": ["card9", "card10", "card11", "card12", "card13"]
    }`;

    const result = await model.generateContent(prompt);
    const response = await result.response;
    const text = response.text();
    // A real response might have ```json ... ``` markdown, so let's strip that.
    const jsonText = text.replace(/```json\n/g, "").replace(/```/g, "");
    return JSON.parse(jsonText);
  }
}
