interface HandDisplayProps {
  cards: string[];
  title?: string;
  rows?: {
    back?: string[];
    middle?: string[];
    front?: string[];
  };
}

const SUIT_SYMBOLS = { H: '♥️', D: '♦️', C: '♣️', S: '♠️' };
const SUIT_COLORS = { H: 'text-red-500', D: 'text-red-500', C: 'text-slate-900', S: '♠️' };

function Card({ card }: { card: string }) {
  const rank = card.slice(0, -1);
  const suit = card.slice(-1) as 'H' | 'D' | 'C' | 'S';
  const colorClass = SUIT_COLORS[suit];

  return (
    <div className="bg-white rounded-lg aspect-[3/4] flex flex-col items-center justify-center p-2 shadow-md border border-slate-200">
      <span className="text-lg font-bold text-slate-800">{rank}</span>
      <span className={`text-xl ${colorClass}`}>{SUIT_SYMBOLS[suit]}</span>
    </div>
  );
}

export default function HandDisplay({ cards, title, rows }: HandDisplayProps) {
  if (rows) {
    return (
      <div className="bg-slate-800/50 backdrop-blur rounded-2xl p-6 border border-slate-700 space-y-4">
        {title && (
          <h3 className="text-xl font-semibold mb-4">{title}</h3>
        )}

        {rows.back && rows.back.length > 0 && (
          <div>
            <div className="text-sm text-slate-400 mb-2 flex items-center gap-2">
              <span className="font-semibold">Back Row</span>
              <span className="text-xs bg-slate-700 px-2 py-0.5 rounded">5 cards - Strongest</span>
            </div>
            <div className="grid grid-cols-5 gap-2">
              {rows.back.map((card, i) => <Card key={i} card={card} />)}
            </div>
          </div>
        )}

        {rows.middle && rows.middle.length > 0 && (
          <div>
            <div className="text-sm text-slate-400 mb-2 flex items-center gap-2">
              <span className="font-semibold">Middle Row</span>
              <span className="text-xs bg-slate-700 px-2 py-0.5 rounded">5 cards - Medium</span>
            </div>
            <div className="grid grid-cols-5 gap-2">
              {rows.middle.map((card, i) => <Card key={i} card={card} />)}
            </div>
          </div>
        )}

        {rows.front && rows.front.length > 0 && (
          <div>
            <div className="text-sm text-slate-400 mb-2 flex items-center gap-2">
              <span className="font-semibold">Front Row</span>
              <span className="text-xs bg-slate-700 px-2 py-0.5 rounded">3 cards - Weakest</span>
            </div>
            <div className="grid grid-cols-3 gap-2 max-w-[12rem]">
              {rows.front.map((card, i) => <Card key={i} card={card} />)}
            </div>
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="bg-slate-800/50 backdrop-blur rounded-2xl p-6 border border-slate-700">
      {title && (
        <h3 className="text-xl font-semibold mb-4">{title}</h3>
      )}
      <div className="grid grid-cols-7 gap-2">
        {cards.map((card, i) => <Card key={i} card={card} />)}
      </div>
    </div>
  );
}
