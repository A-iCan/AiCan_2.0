export function srtFromSlides(slides: { start_time_ms: number; end_time_ms: number; transcript?: string }[]) {
  const fmt = (ms:number) => {
    const h = Math.floor(ms/3600000), m = Math.floor(ms%3600000/60000),
          s = Math.floor(ms%60000/1000), t = ms%1000;
    return `${String(h).padStart(2,'0')}:${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')},${String(t).padStart(3,'0')}`;
  };
  return slides.map((sl,i)=>[
    `${i+1}`, `${fmt(sl.start_time_ms)} --> ${fmt(sl.end_time_ms)}`, (sl.transcript||'').trim(), ''
  ].join('\n')).join('\n');
}

