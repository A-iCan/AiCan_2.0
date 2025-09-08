import { GoogleGenAI, Type } from "@google/genai";
import { Message } from '../types';

const ai = new GoogleGenAI({ apiKey: process.env.API_KEY });

const responseSchema = {
    type: Type.OBJECT,
    properties: {
        text: {
            type: Type.STRING,
            description: "A friendly, conversational response to the user's query. Be helpful and clear."
        },
        flights: {
            type: Type.ARRAY,
            description: "A list of fictional flights matching the user's request. Can be empty.",
            items: {
                type: Type.OBJECT,
                properties: {
                    id: { type: Type.STRING, description: "A unique identifier for the flight." },
                    airline: { type: Type.STRING, description: "The name of the airline." },
                    airlineLogoUrl: { type: Type.STRING, description: "A URL for the airline's logo. Use a placeholder like https://logo.clearbit.com/airfrance.com" },
                    flightNumber: { type: Type.STRING, description: "The flight number, e.g., 'UA 245'." },
                    from: {
                        type: Type.OBJECT,
                        properties: {
                            code: { type: Type.STRING, description: "3-letter IATA airport code for departure city, e.g., 'SFO'." },
                            name: { type: Type.STRING, description: "Full name of the departure airport/city." },
                            time: { type: Type.STRING, description: "Departure time, e.g., '08:30'." },
                        },
                         required: ['code', 'name', 'time']
                    },
                    to: {
                        type: Type.OBJECT,
                        properties: {
                            code: { type: Type.STRING, description: "3-letter IATA airport code for arrival city, e.g., 'JFK'." },
                            name: { type: Type.STRING, description: "Full name of the arrival airport/city." },
                            time: { type: Type.STRING, description: "Arrival time, e.g., '16:55'." },
                        },
                        required: ['code', 'name', 'time']
                    },
                    duration: { type: Type.STRING, description: "Total flight duration, e.g., '5h 25m'." },
                    price: { type: Type.NUMBER, description: "Price of the flight in USD." },
                    stops: { type: Type.INTEGER, description: "Number of stops. 0 for direct." },
                    layovers: {
                        type: Type.ARRAY,
                        description: "Optional. A list of layovers for flights with one or more stops.",
                        items: {
                            type: Type.OBJECT,
                            properties: {
                                duration: { type: Type.STRING, description: "Duration of the layover, e.g., '2h 30m'." },
                                airportCode: { type: Type.STRING, description: "3-letter IATA code for the layover airport, e.g., 'ORD'." },
                                airportName: { type: Type.STRING, description: "Full name of the layover airport." }
                            },
                            required: ['duration', 'airportCode', 'airportName']
                        }
                    },
                    pricePrediction: {
                        type: Type.OBJECT,
                        description: "A recommendation on whether to buy the ticket now or wait, based on fictional price trends.",
                        properties: {
                            recommendation: {
                                type: Type.STRING,
                                description: "The recommendation, either 'Buy Now' or 'Wait'."
                            },
                            advice: {
                                type: Type.STRING,
                                description: "A short sentence explaining the recommendation, e.g., 'Prices are not likely to get any lower.'"
                            },
                        },
                        required: ['recommendation', 'advice']
                    },
                },
                 required: ['id', 'airline', 'airlineLogoUrl', 'flightNumber', 'from', 'to', 'duration', 'price', 'stops', 'pricePrediction']
            }
        },
        suggestions: {
            type: Type.ARRAY,
            description: "A list of 3-4 helpful and relevant follow-up questions the user might ask.",
            items: { type: Type.STRING }
        }
    },
    required: ['text', 'suggestions']
};


export const generateResponse = async (prompt: string): Promise<Message> => {
    try {
        const response = await ai.models.generateContent({
            model: "gemini-2.5-flash",
            contents: prompt,
            config: {
                systemInstruction: `You are a precise and efficient travel assistant, like Google Assistant or Siri. Your goal is to help users find flights conversationally. Be friendly, helpful, and direct.

When the user asks for flights, provide a conversational answer in the 'text' field.

If the user is asking for flights, you MUST generate a list of 1 to 3 realistic but fictional flights based on their request.

When generating flights with layovers, prioritize 'smart layovers'. These are connections with reasonable durations (e.g., 2-5 hours) at major airports known for good amenities. Highlight these smart layovers in your conversational 'text' response. For each layover, provide its duration, IATA code, and full airport name in the 'layovers' array.

For EACH flight, you must provide a 'pricePrediction'. Analyze fictional market data and advise the user whether to 'Buy Now' or 'Wait'. Provide a short sentence of advice explaining your reasoning (e.g., 'Prices are at their lowest for this route.' or 'Prices are likely to drop in the next two weeks.').

If a user asks to set a price alert (e.g., "notify me when the price drops"), confirm that you understand the request in your conversational 'text' response and instruct them to click the 'Set Alert' button on the relevant flight card to finalize it. For example: "You got it! To set up the alert, just click the 'Set Alert' button on that flight card and enter your details."

If the user's request is ambiguous (e.g., 'flights to Europe'), provide some popular example routes and prices in the 'text' field and do not generate flight cards.

Always provide 3-4 helpful and relevant follow-up suggestions in the 'suggestions' array. These should anticipate the user's next logical question.

You must respond in the requested JSON format.`,
                responseMimeType: "application/json",
                responseSchema: responseSchema,
            },
        });

        const jsonStr = response.text.trim();
        const parsedResponse = JSON.parse(jsonStr);

        return {
            id: `ai-${Date.now()}`,
            sender: 'ai',
            text: parsedResponse.text,
            flights: parsedResponse.flights || [],
            suggestions: parsedResponse.suggestions || [],
            timestamp: new Date().toISOString(),
        };

    } catch (error) {
        console.error("Error calling Gemini API:", error);
        // Fallback to a generic error message
        return {
            id: `err-${Date.now()}`,
            sender: 'ai',
            text: "I'm sorry, I seem to be having some trouble connecting to my brain. Please try again in a moment.",
            suggestions: ["Try again", "Find flights from SFO to LAX"],
            timestamp: new Date().toISOString()
        };
    }
};
