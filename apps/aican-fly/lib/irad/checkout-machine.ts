/**
 * XState Checkout Flow for iRAD Commerce Evolution
 * Handles complex checkout state management with webhook integration
 */

import { createMachine, assign, ActorRefFrom } from 'xstate';
import { v4 as uuidv4 } from 'uuid';

// Checkout context types
export interface CheckoutContext {
  correlationId: string;
  sessionId: string;
  customerId?: string;
  bookingData?: {
    flightId: string;
    passengerCount: number;
    passengers: Array<{
      firstName: string;
      lastName: string;
      email: string;
      dateOfBirth: string;
    }>;
    totalAmount: number;
    currency: string;
  };
  paymentIntent?: {
    id: string;
    status: string;
    clientSecret: string;
  };
  error?: {
    code: string;
    message: string;
    details?: any;
  };
  retryCount: number;
  webhookStatus?: 'pending' | 'received' | 'processed' | 'failed';
}

// Checkout events
export type CheckoutEvent =
  | { type: 'START_CHECKOUT'; bookingData: CheckoutContext['bookingData'] }
  | { type: 'VALIDATE_DATA' }
  | { type: 'CREATE_PAYMENT_INTENT' }
  | { type: 'PAYMENT_CONFIRMED' }
  | { type: 'PAYMENT_FAILED'; error: CheckoutContext['error'] }
  | { type: 'WEBHOOK_RECEIVED'; status: 'success' | 'failure' }
  | { type: 'RETRY' }
  | { type: 'TIMEOUT' }
  | { type: 'CANCEL' }
  | { type: 'RESET' };

// Service implementations
const checkoutServices = {
  validateBookingData: async (context: CheckoutContext) => {
    const { bookingData } = context;
    
    if (!bookingData) {
      throw new Error('No booking data provided');
    }
    
    if (!bookingData.flightId || !bookingData.passengers || bookingData.passengers.length === 0) {
      throw new Error('Invalid booking data: missing flight or passengers');
    }
    
    // Validate passenger data
    for (const passenger of bookingData.passengers) {
      if (!passenger.firstName || !passenger.lastName || !passenger.email) {
        throw new Error('Invalid passenger data: missing required fields');
      }
    }
    
    return { valid: true };
  },

  createPaymentIntent: async (context: CheckoutContext) => {
    const response = await fetch('/api/payments/create-intent', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Correlation-ID': context.correlationId,
      },
      body: JSON.stringify({
        sessionId: context.sessionId,
        bookingData: context.bookingData,
      }),
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.message || 'Failed to create payment intent');
    }

    return await response.json();
  },

  processWebhook: async (context: CheckoutContext) => {
    // Wait for webhook confirmation
    return new Promise((resolve, reject) => {
      const timeout = setTimeout(() => {
        reject(new Error('Webhook timeout'));
      }, 30000); // 30 second timeout

      // This would be implemented with a real-time subscription
      // For now, we'll simulate webhook processing
      setTimeout(() => {
        clearTimeout(timeout);
        resolve({ status: 'processed' });
      }, 2000);
    });
  },
};

// Checkout state machine
export const checkoutMachine = createMachine({
  id: 'checkout',
  initial: 'idle',
  context: {
    correlationId: '',
    sessionId: '',
    retryCount: 0,
  } as CheckoutContext,
  states: {
    idle: {
      on: {
        START_CHECKOUT: {
          target: 'validating',
          actions: assign({
            correlationId: () => uuidv4(),
            sessionId: () => uuidv4(),
            bookingData: ({ event }) => event.bookingData,
            retryCount: 0,
          }),
        },
      },
    },

    validating: {
      invoke: {
        src: 'validateBookingData',
        onDone: {
          target: 'creating_payment_intent',
          actions: assign({
            error: undefined,
          }),
        },
        onError: {
          target: 'validation_error',
          actions: assign({
            error: ({ event }) => ({
              code: 'VALIDATION_ERROR',
              message: event.error?.message || 'Validation failed',
              details: event.error,
            }),
          }),
        },
      },
    },

    validation_error: {
      on: {
        RETRY: {
          target: 'validating',
          guard: ({ context }) => context.retryCount < 3,
          actions: assign({
            retryCount: ({ context }) => context.retryCount + 1,
          }),
        },
        CANCEL: 'cancelled',
        RESET: 'idle',
      },
    },

    creating_payment_intent: {
      invoke: {
        src: 'createPaymentIntent',
        onDone: {
          target: 'awaiting_payment',
          actions: assign({
            paymentIntent: ({ event }) => event.output,
            error: undefined,
          }),
        },
        onError: {
          target: 'payment_error',
          actions: assign({
            error: ({ event }) => ({
              code: 'PAYMENT_INTENT_ERROR',
              message: event.error?.message || 'Failed to create payment intent',
              details: event.error,
            }),
          }),
        },
      },
    },

    awaiting_payment: {
      on: {
        PAYMENT_CONFIRMED: {
          target: 'processing_webhook',
          actions: assign({
            webhookStatus: 'pending',
          }),
        },
        PAYMENT_FAILED: {
          target: 'payment_error',
          actions: assign({
            error: ({ event }) => event.error,
          }),
        },
        TIMEOUT: 'payment_timeout',
      },
    },

    processing_webhook: {
      invoke: {
        src: 'processWebhook',
        onDone: {
          target: 'completed',
          actions: assign({
            webhookStatus: 'processed',
          }),
        },
        onError: {
          target: 'webhook_error',
          actions: assign({
            webhookStatus: 'failed',
            error: ({ event }) => ({
              code: 'WEBHOOK_ERROR',
              message: event.error?.message || 'Webhook processing failed',
              details: event.error,
            }),
          }),
        },
      },
      on: {
        WEBHOOK_RECEIVED: [
          {
            target: 'completed',
            guard: ({ event }) => event.status === 'success',
            actions: assign({
              webhookStatus: 'received',
            }),
          },
          {
            target: 'webhook_error',
            actions: assign({
              webhookStatus: 'failed',
              error: () => ({
                code: 'WEBHOOK_FAILURE',
                message: 'Webhook reported failure',
              }),
            }),
          },
        ],
      },
    },

    payment_error: {
      on: {
        RETRY: {
          target: 'creating_payment_intent',
          guard: ({ context }) => context.retryCount < 3,
          actions: assign({
            retryCount: ({ context }) => context.retryCount + 1,
            error: undefined,
          }),
        },
        CANCEL: 'cancelled',
        RESET: 'idle',
      },
    },

    payment_timeout: {
      on: {
        RETRY: {
          target: 'awaiting_payment',
          guard: ({ context }) => context.retryCount < 2,
          actions: assign({
            retryCount: ({ context }) => context.retryCount + 1,
          }),
        },
        CANCEL: 'cancelled',
      },
    },

    webhook_error: {
      on: {
        RETRY: {
          target: 'processing_webhook',
          guard: ({ context }) => context.retryCount < 3,
          actions: assign({
            retryCount: ({ context }) => context.retryCount + 1,
            webhookStatus: 'pending',
          }),
        },
        CANCEL: 'cancelled',
      },
    },

    completed: {
      type: 'final',
      entry: () => {
        console.log('Checkout completed successfully');
      },
    },

    cancelled: {
      type: 'final',
      entry: () => {
        console.log('Checkout cancelled');
      },
    },
  },
}, {
  services: checkoutServices,
});

export type CheckoutMachine = typeof checkoutMachine;
export type CheckoutActor = ActorRefFrom<CheckoutMachine>;