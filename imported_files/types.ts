
export interface Layover {
  duration: string;
  airportCode: string;
  airportName: string;
}

export interface Flight {
  id: string;
  airline: string;
  airlineLogoUrl: string;
  flightNumber: string;
  from: {
    code: string;
    name: string;
    time: string;
  };
  to: {
    code: string;
    name: string;
    time: string;
  };
  duration: string;
  price: number;
  stops: number;
  layovers?: Layover[];
  pricePrediction: {
    recommendation: 'Buy Now' | 'Wait';
    advice: string;
  };
}

export interface Message {
  id: string;
  sender: 'user' | 'ai';
  text: string;
  flights?: Flight[];
  suggestions?: string[];
  timestamp: string;
}
