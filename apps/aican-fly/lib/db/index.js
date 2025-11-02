/**
 * Database module exports
 */

// Re-export from OrderStateService.cjs
const { OrderStateService, orderStateService } = require('./OrderStateService.cjs');

module.exports = {
  OrderStateService,
  orderStateService
};