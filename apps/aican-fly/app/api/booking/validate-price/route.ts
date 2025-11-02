import { NextResponse } from 'next/server';
import { bookingService } from '@/services/BookingService';
import { z } from 'zod';

// Define schema (simplified)
const ValidatePriceSchema = z.object({
  flightOffer: z.object({
    type: z.literal('flight-offer'),
    id: z.string(),
    price: z.object({ total: z.string(), currency: z.string() }),
  }).passthrough(),
});

export async function POST(request: Request) {
  // TODO: Implement Authentication
  try {
    const body = await request.json();
    const { flightOffer: originalOffer } = ValidatePriceSchema.parse(body);

    const validatedOffer = await bookingService.validatePrice(originalOffer);

    const originalPrice = parseFloat(originalOffer.price.total);
    const currentPrice = parseFloat(validatedOffer.price.total);

    if (Math.abs(currentPrice - originalPrice) > 0.01) {
        return NextResponse.json({
            status: 'PRICE_CHANGE',
            updatedOffer: validatedOffer
        }, { status: 409 }); // 409 Conflict
    }

    return NextResponse.json({ status: 'VALIDATED', updatedOffer: validatedOffer });

  } catch (error) {
    if (error instanceof z.ZodError) {
      return NextResponse.json({ error: 'Invalid input', details: error.errors }, { status: 400 });
    }
    return NextResponse.json({ error: (error as Error).message }, { status: 500 });
  }
}