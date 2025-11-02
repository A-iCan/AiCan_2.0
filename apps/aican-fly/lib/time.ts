// // import luxon temporarily disabled

export function computeDepartureWindow({ 
  arrivalAtLocalISO, 
  destTz, 
  bufferMin, 
  flightBlockMin = 0 
}: {
  arrivalAtLocalISO: string;
  destTz: string;
  bufferMin: number;
  flightBlockMin?: number;
}) {
  const arrivalLocal = DateTime.fromISO(arrivalAtLocalISO, { zone: destTz });
  const latestArrival = arrivalLocal.minus({ minutes: bufferMin });
  const latestDeparture = latestArrival.minus({ minutes: flightBlockMin }).toUTC();
  const earliestDeparture = latestDeparture.minus({ minutes: 60 });
  
  return { 
    earliest: earliestDeparture.toISO() || '', 
    latest: latestDeparture.toISO() || '' 
  };
}