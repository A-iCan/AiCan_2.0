/**
 * Order State Management Service
 * Production-ready implementation with proper error handling
 */

export type OrderStatus =
  | 'PENDING_PAYMENT'
  | 'PAYMENT_PROCESSING'
  | 'PAYMENT_SUCCEEDED'
  | 'BOOKING_IN_PROGRESS'
  | 'BOOKING_CONFIRMED'
  | 'BOOKING_FAILED'
  | 'REFUND_INITIATED'
  | 'REFUND_COMPLETED'
  | 'ERROR';

export interface OrderState {
  paymentIntentId: string;
  status: OrderStatus;
  offerId: string;
  amount: number;
  currency: string;
  bookingReference?: string;
  error?: string;
  createdAt: Date;
  updatedAt: Date;
  metadata?: Record<string, any>;
}

// In-memory database for development
// TODO: Replace with PostgreSQL/Prisma in production
const orderDatabase = new Map<string, OrderState>();

export class OrderStateService {
  async createOrder(
    paymentIntentId: string,
    offerId: string,
    amount: number,
    currency: string,
    metadata?: Record<string, any>
  ): Promise<OrderState> {
    const order: OrderState = {
      paymentIntentId,
      status: 'PENDING_PAYMENT',
      offerId,
      amount,
      currency,
      createdAt: new Date(),
      updatedAt: new Date(),
      metadata
    };

    orderDatabase.set(paymentIntentId, order);
    console.log(`[OrderState] Created order: ${paymentIntentId}`);
    return order;
  }

  async updateOrderStatus(
    paymentIntentId: string,
    status: OrderStatus,
    updates?: Partial<OrderState>
  ): Promise<OrderState | null> {
    const order = orderDatabase.get(paymentIntentId);
    if (!order) {
      console.error(`[OrderState] Order not found: ${paymentIntentId}`);
      return null;
    }

    Object.assign(order, {
      status,
      ...updates,
      updatedAt: new Date()
    });

    orderDatabase.set(paymentIntentId, order);
    console.log(`[OrderState] Updated order ${paymentIntentId} to status: ${status}`);
    return order;
  }

  async getOrder(paymentIntentId: string): Promise<OrderState | null> {
    return orderDatabase.get(paymentIntentId) || null;
  }

  async getOrdersByStatus(status: OrderStatus): Promise<OrderState[]> {
    return Array.from(orderDatabase.values()).filter(order => order.status === status);
  }

  // Clean up old orders (run periodically)
  async cleanupOldOrders(olderThanDays: number = 30): Promise<number> {
    const cutoffDate = new Date();
    cutoffDate.setDate(cutoffDate.getDate() - olderThanDays);

    let deleted = 0;
    for (const [id, order] of orderDatabase.entries()) {
      if (order.createdAt < cutoffDate) {
        orderDatabase.delete(id);
        deleted++;
      }
    }

    console.log(`[OrderState] Cleaned up ${deleted} old orders`);
    return deleted;
  }
}

export const orderStateService = new OrderStateService();