/**
 * Order Status Polling Endpoint
 * Allows frontend to check booking status after payment
 */
import { NextRequest, NextResponse } from 'next/server';
import { orderStateService } from '@/lib/db/OrderStateService';

export async function GET(
  request: NextRequest,
  { params }: { params: { paymentIntentId: string } }
) {
  try {
    const { paymentIntentId } = params;

    if (!paymentIntentId) {
      return NextResponse.json(
        { error: 'Payment intent ID required' },
        { status: 400 }
      );
    }

    const order = await orderStateService.getOrder(paymentIntentId);

    if (!order) {
      return NextResponse.json(
        { error: 'Order not found' },
        { status: 404 }
      );
    }

    // Return order status and relevant details
    return NextResponse.json({
      status: order.status,
      bookingReference: order.bookingReference,
      error: order.error,
      updatedAt: order.updatedAt,
      metadata: order.metadata
    });

  } catch (error) {
    console.error('[OrderStatus] Error fetching order status:', error);
    return NextResponse.json(
      { error: 'Failed to fetch order status' },
      { status: 500 }
    );
  }
}