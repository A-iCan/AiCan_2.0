import { NextResponse } from 'next/server';
import { bookingService } from '@/services/BookingService';
import { z } from 'zod';

// Define schema (simplified travelers)
const CreateOrderSchema = z.object({
  validatedOffer: z.object({ /* structure matching FlightOffer */ }).passthrough(),
  travelers: z.array(z.object({
      id: z.string(),
      name: z.object({ firstName: z.string(), lastName: z.string() })
  })),
  paymentIntentId: z.string().min(1),
});

export async function POST(request: Request) {
  // TODO: Implement Authentication

  try {
    const body = await request.json();
    const data = CreateOrderSchema.parse(body);

    // Execute Order Creation (Includes Payment Verification and GDS Booking)
    const result = await bookingService.createOrder(
        data.validatedOffer,
        data.travelers,
        data.paymentIntentId
    );

    return NextResponse.json(result, { status: 201 }); // 201 Created

  } catch (error) {
    if (error instanceof z.ZodError) {
      return NextResponse.json({ error: 'Invalid input', details: error.errors }, { status: 400 });
    }
    // The BookingService handles refunds internally; return the user-friendly error message.
    return NextResponse.json({ error: (error as Error).message || 'Failed to create booking' }, { status: 500 });
  }
}