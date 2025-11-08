// Scenario-of-the-Day templates
// Authority: Standard Operating Procedure v24.1

export interface Scenario {
  id: string;
  title: string;
  description: string;
  cards: string[];
  challenge: string;
  solution: {
    front: string[];
    middle: string[];
    back: string[];
    rationale: string[];
  };
  royalties: {
    front: number;
    middle: number;
    back: number;
    total: number;
  };
  variant?: "six_pairs" | "three_straights" | "standard";
}

export const SCENARIO_TEMPLATES: Scenario[] = [
  {
    id: "scenario-001",
    title: "Royal Flush Dilemma",
    description: "You have a royal flush possibility. How do you arrange to maximize royalties while avoiding foul?",
    cards: ["AS", "KS", "QS", "JS", "TS", "9H", "8H", "7H", "6H", "5H", "4D", "3D", "2D"],
    challenge: "Maximize royalties without fouling",
    solution: {
      front: ["4D", "3D", "2D"],
      middle: ["9H", "8H", "7H", "6H", "5H"],
      back: ["AS", "KS", "QS", "JS", "TS"],
      rationale: [
        "Back: Royal flush (highest possible hand)",
        "Middle: Straight flush (second highest)",
        "Front: High card (weakest, but legal)"
      ]
    },
    royalties: {
      front: 0,
      middle: 15,
      back: 25,
      total: 40
    },
    variant: "standard"
  },
  {
    id: "scenario-002",
    title: "Six Pairs Challenge",
    description: "You have six pairs. How do you arrange them optimally?",
    cards: ["AS", "AH", "KS", "KH", "QS", "QH", "JS", "JH", "TS", "TH", "9S", "9H", "8D"],
    challenge: "Arrange six pairs for maximum score",
    solution: {
      front: ["AS", "AH", "KS"],
      middle: ["QS", "QH", "JS", "JH", "TS"],
      back: ["TH", "9S", "9H", "8D", "KH"],
      rationale: [
        "Front: Pair of Aces (royalty)",
        "Middle: Two pairs (Q-Q, J-J)",
        "Back: Mixed pairs and high cards"
      ]
    },
    royalties: {
      front: 1,
      middle: 0,
      back: 0,
      total: 1
    },
    variant: "six_pairs"
  }
];

export function getScenarioOfTheDay(date?: Date): Scenario {
  const targetDate = date || new Date();
  const dayOfYear = Math.floor((targetDate.getTime() - new Date(targetDate.getFullYear(), 0, 0).getTime()) / 86400000);
  const index = dayOfYear % SCENARIO_TEMPLATES.length;
  return SCENARIO_TEMPLATES[index];
}

