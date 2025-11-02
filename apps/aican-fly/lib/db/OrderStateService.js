/**
 * Order State Management Service
 * CommonJS version for test compatibility
 */

// In-memory database for development
const orderDatabase = new Map();

class OrderStateService {
  async createOrder(
    paymentIntentId,
    offerId,
    amount,
    currency,
    metadata = {}
  ) {
    const order = {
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
    paymentIntentId,
    status,
    updates = {}
  ) {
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

  async getOrder(paymentIntentId) {
    return orderDatabase.get(paymentIntentId) || null;
  }

  async getOrdersByStatus(status) {
    return Array.from(orderDatabase.values()).filter(order => order.status === status);
  }

  async cleanupOldOrders(olderThanDays = 30) {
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

const orderStateService = new OrderStateService();

// For ES module compatibility, use both exports
if (typeof module !== 'undefined' && module.exports) {
  module.exports = { OrderStateService, orderStateService };
} else {
  globalThis.OrderStateService = OrderStateService;
  globalThis.orderStateService = orderStateService;
}