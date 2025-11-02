/**
 * Booking Orchestration Service
 * Manages the critical path: Price Validation -> Payment Verification -> Order Creation.
 */
import { getStripeServer } from '@/lib/integrations/stripe';
import { getAmadeusServer } from '@/lib/integrations/amadeus';

// Define core interfaces (Simplified representation)
interface FlightOffer {
    // Structure must match Amadeus Flight Offer object
    type: 'flight-offer';
    id: string;
    price: { currency: string; total: string; };
    // ... other details required by Amadeus
}

interface TravelerInfo {
    // Structure must match Amadeus Traveler object
    id: string;
    name: { firstName: string; lastName: string; };
    // ... other details (DOB, contact, etc.)
}

class BookingService {
    /**
     * Step 1: Validate Price with GDS (Amadeus Flight Offers Price)
     */
    public async validatePrice(offer: FlightOffer): Promise<FlightOffer> {
        console.log(`[BookingService] Validating price for offer ${offer.id}...`);
        const amadeus = getAmadeusServer();

        try {
            const response = await amadeus.shopping.flightOffers.pricing.post(
                JSON.stringify({
                    data: {
                        type: 'flight-offers-pricing',
                        flightOffers: [offer],
                    }
                })
            );

            // Return the validated offer (price might have changed)
            return response.data.flightOffers[0];

        } catch (error) {
            console.error("[BookingService] Amadeus Price validation failed:", error);
            // Treat API errors as validation failure
            throw new Error("Failed to validate flight price with GDS.");
        }
    }

    /**
     * Step 2 & 3: Create Order (Post-Payment)
     * Verifies payment and executes the booking with the GDS (Amadeus Flight Create Orders).
     */
    public async createOrder(validatedOffer: FlightOffer, travelers: TravelerInfo[], paymentIntentId: string) {
        console.log(`[BookingService] Creating order for PI: ${paymentIntentId}...`);

        // Step 2: Verify Payment Status with Stripe (Security Critical)
        const paymentVerified = await this.verifyPayment(paymentIntentId);
        if (!paymentVerified) {
            throw new Error("Payment verification failed. Cannot proceed with booking.");
        }

        // Step 3: Execute Booking with GDS
        const amadeus = getAmadeusServer();
        try {
            console.log("[BookingService] Executing booking with Amadeus...");

            const response = await amadeus.booking.flightOrders.post(
                JSON.stringify({
                    data: {
                        type: 'flight-order',
                        flightOffers: [validatedOffer],
                        travelers: travelers,
                    }
                })
            );

            // Success: Return the PNR and booking details
            return { success: true, bookingDetails: response.data };

        } catch (error) {
            // CRITICAL PATH: Booking failed AFTER payment. Initiate refund.
            console.error("[BookingService] GDS Order creation failed. Initiating refund.", error);
            await this.initiateRefund(paymentIntentId);
            throw new Error("Booking failed with the airline. A refund has been initiated.");
        }
    }

    private async verifyPayment(paymentIntentId: string): Promise<boolean> {
        try {
            const stripe = getStripeServer();
            const paymentIntent = await stripe.paymentIntents.retrieve(paymentIntentId);
            // Ensure the payment was successful
            return paymentIntent.status === 'succeeded';
        } catch (error) {
            console.error("[BookingService] Stripe payment verification error:", error);
            return false;
        }
    }

    private async initiateRefund(paymentIntentId: string): Promise<void> {
        try {
            const stripe = getStripeServer();
            await stripe.refunds.create({ payment_intent: paymentIntentId });
            console.log(`[BookingService] Refund initiated for ${paymentIntentId}.`);
        } catch (error) {
            // If refund fails, manual intervention is required. Log critically.
            console.error(`[CRITICAL] Refund FAILED for ${paymentIntentId}. Manual action required!`, error);
        }
    }
}

export const bookingService = new BookingService();