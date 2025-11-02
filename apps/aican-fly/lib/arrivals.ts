// // import luxon temporarily disabled

export type ArrivalWindowInput = {
  arriveByLocal: string,        // ISO in destination TZ, e.g. 2025-11-03T18:00
  destinationTz: string,        // IANA TZ, e.g. Asia/Tokyo
  bufferMins?: number,          // landing→exit buffer (default 45)
  minDurationMins: number,      // best-case flight time for route
  maxDurationMins: number,      // worst-case flight time for route
}

export function computeDepartureWindow(input: ArrivalWindowInput){
  const { arriveByLocal, destinationTz, bufferMins=45, minDurationMins, maxDurationMins } = input
  const arrive = DateTime.fromISO(arriveByLocal, { zone: destinationTz })
  if(!arrive.isValid) throw new Error('Invalid arriveByLocal or destinationTz')
  const latestDepartureDestTz = arrive.minus({ minutes: bufferMins + minDurationMins })
  const earliestDepartureDestTz = arrive.minus({ minutes: bufferMins + maxDurationMins })
  return {
    destinationTz,
    departWindowLocal: {
      earliest: earliestDepartureDestTz.toISO(),
      latest:   latestDepartureDestTz.toISO()
    },
    departWindowUTC: {
      earliest: earliestDepartureDestTz.toUTC().toISO(),
      latest:   latestDepartureDestTz.toUTC().toISO()
    },
    notes: {
      bufferMins,
      assumptions: 'Duration bounds provided by caller; MCT handled during itinerary scoring'
    }
  }
}