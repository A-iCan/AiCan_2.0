export default function PriceBadge({price, conf}: {price: number, conf?: number}) {
  const badge = conf != null ? (conf > 0.7 ? 'Likely to drop' : 'Stable') : 'Est.'
  return (
    <span className="inline-flex items-center rounded-full bg-white text-black font-bold text-xs px-2 py-1">
      ${price.toLocaleString()} 
      <span className="ml-2 text-[10px] uppercase opacity-70">{badge}</span>
    </span>
  )
}