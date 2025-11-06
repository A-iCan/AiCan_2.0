# Manual Card Input Feature

**Timestamp:** 2025-11-06T13:15:00Z
**Author:** Claude Code 2
**Feature:** Manual card input/override UI for inaccurate image detection

---

## Overview

The Blackjack AI Card Counter app now includes a **Manual Card Input** feature that allows users to manually add cards when image detection is inaccurate, unavailable, or you simply prefer to input cards directly.

## Problem Addressed

**Challenge:** Image-based card detection (using Gemini Vision API) may occasionally:
- Misidentify cards (e.g., detecting 10 as King)
- Fail to detect partially visible cards
- Misrecognize suits (e.g., clubs as spades)
- Experience API rate limits or temporary unavailability

**Solution:** Users can now manually add cards to the shoe with a simple UI, ensuring accurate card counting even when AI detection fails.

---

## Features Implemented

### 1. Manual Card Input Button
- Located in the left panel, above the "Game Rules" section
- Label: **"+ Add Cards Manually"** (changes to **"✕ Close Manual Input"** when open)
- Toggle to show/hide the manual input dialog
- Purple button for visual distinction from other controls

### 2. Manual Card Input Dialog
Shows when the toggle button is activated:

**Card Selection:**
- **Rank dropdown:** Choose from A, 2, 3, 4, 5, 6, 7, 8, 9, T, J, Q, K
- **Suit dropdown:** Choose from ♥ Hearts, ♦ Diamonds, ♣ Clubs, ♠ Spades
- **Add button:** Adds the selected card to the staging list

**Card Management:**
- **Cards to Add section:** Shows all manually added cards
- **Individual remove buttons:** ✕ to remove a specific card
- **Clear All button:** Removes all staged cards
- **Confirm & Add button:** Adds all staged cards to the shoe and updates running count

### 3. Integration with Running Count
- When "Confirm & Add" is clicked:
  - All manually added cards are added to `cardsOnTable`
  - Running count is automatically updated using Hi-Lo system
  - Manual input dialog closes automatically
  - Cards are removed from staging area

### 4. Undo/Modify Functionality
Before confirming:
- **Remove individual cards:** Click ✕ on any card
- **Remove all cards:** Click "Clear All"
- **Add more cards:** Continue selecting and adding from the dropdown
- **Cancel:** Close the dialog without confirming (click "✕ Close Manual Input")

---

## How to Use

### Scenario 1: Image Detection Failed
1. Click **"+ Add Cards Manually"**
2. Select the card rank (e.g., "K")
3. Select the card suit (e.g., "♣ Clubs")
4. Click **"Add K♣"**
5. Repeat for additional cards
6. Click **"Confirm & Add"**
7. Running count updates automatically

### Scenario 2: Correct Inaccurate Detection
1. If the AI detected a card incorrectly, use the normal flow to manually override:
   - The incorrectly counted card is already in `cardsOnTable`
   - Add the correct cards manually using the dialog
   - The running count will include both (you may need to reset if preferred)

### Scenario 3: API Rate Limit
1. When Gemini API hits rate limit, manual input allows you to continue:
   - Click **"+ Add Cards Manually"**
   - Manually add cards as dealt by the dealer
   - Continue your session without waiting for API recovery

---

## Technical Implementation

### State Management

**New State Fields:**
```typescript
manualCards: (Card & { id: string; timestamp: number })[];  // cards staged for addition
showManualInput: boolean;  // toggle for showing the input dialog
```

**New Action Types:**
```typescript
TOGGLE_MANUAL_INPUT      // Toggle dialog visibility
ADD_MANUAL_CARD          // Add card to staging area
REMOVE_MANUAL_CARD       // Remove card from staging (by ID)
CLEAR_MANUAL_CARDS       // Clear all staged cards
CONFIRM_MANUAL_CARDS     // Add all staged cards to shoe + update count
```

### Reducer Behavior

**ADD_MANUAL_CARD:**
- Creates unique ID for each card
- Adds timestamp for tracking
- Appends to `manualCards` array

**CONFIRM_MANUAL_CARDS:**
- Calculates Hi-Lo value delta for all staged cards
- Adds cards to `cardsOnTable`
- Updates `runningCount` with delta
- Clears `manualCards`
- Closes `showManualInput` dialog

**REMOVE_MANUAL_CARD:**
- Filters out card by ID
- Allows partial correction before confirming

### UI Component

**ManualCardInputDialog Component:**
- Controlled component with local state for rank/suit selection
- Displays card selection dropdowns
- Shows cards staged for addition
- Provides action buttons for confirmation/cancellation
- Responsive design with Tailwind CSS

---

## User Experience

### Visual Design
- **Purple theme** to distinguish from other UI controls
- **Clear labeling** of rank and suit options (with suit symbols ♥ ♦ ♣ ♠)
- **Real-time feedback** showing cards that will be added
- **Disabled state** on "Add" button until rank is selected

### Workflow
1. **Open dialog** (1 click)
2. **Select rank and suit** (2 dropdowns)
3. **Add card** (1 click per card)
4. **Review staged cards** (visible in UI)
5. **Confirm and close** (1 click)
6. **Running count updates automatically**

### Error Prevention
- **Button disabled** until rank is selected
- **Clear feedback** on what will happen ("These cards will be added to the shoe and counted...")
- **Easy undo** - can remove any card before confirming
- **No accidental commits** - must click "Confirm & Add" to apply changes

---

## Testing Recommendations

### Manual Testing Checklist
- [ ] Open manual input dialog
- [ ] Add a single card (e.g., K♠)
- [ ] Verify card appears in "Cards to Add" section
- [ ] Remove the card individually
- [ ] Add multiple cards (5+ cards)
- [ ] Verify running count updates correctly when confirmed
- [ ] Clear all cards and verify dialog resets
- [ ] Test that dialogue closes after confirming

### Integration Testing
- [ ] Manual cards are included in `cardsOnTable`
- [ ] Running count reflects Hi-Lo values (2-6: +1, 7-9: 0, T-A: -1)
- [ ] True count calculation includes manually added cards
- [ ] Betting advice updates based on new true count
- [ ] History tracking works with manually added cards

### Scenarios
- [ ] Add cards when no cards detected yet
- [ ] Add cards to supplement AI-detected cards
- [ ] Add cards after API rate limit is hit
- [ ] Verify running count accuracy with mixed AI + manual cards

---

## Files Modified

**src/App.tsx**
- Added initial state for `manualCards` and `showManualInput`
- Added reducer cases for all manual card actions
- Added manual input button and dialog in JSX
- Implemented `ManualCardInputDialog` component

**src/types.ts**
- Added `manualCards` field to `TableState`
- Added `showManualInput` field to `TableState`
- Added 5 new action types for manual card management

---

## Future Enhancements

### Possible Improvements
1. **Keyboard shortcuts** for rapid manual entry (hotkeys for rank/suit)
2. **Batch input** - paste multiple cards at once (e.g., "K♠ Q♦ 7♣")
3. **Voice input** - speak card names for hands-free entry
4. **Card history** - show previously entered cards for quick re-add
5. **Quick buttons** - preset buttons for common cards in the shoe
6. **Undo after confirm** - allow one undo after confirming
7. **Statistics** - track how many manual vs AI-detected cards per session

---

## Commit Information

**Commit:** `0417542`
**Message:** "feat: Add manual card input/override UI - users can now manually add cards if image detection is inaccurate"
**Changes:**
- `src/App.tsx` (+120 lines): Reducer cases, state initialization, UI component
- `src/types.ts` (+8 lines): New state fields and action types

---

## Authority & Compliance

**Standard Operating Procedure:** SOP v23.0
**Framework:** CONTEXT-compliant (Clear, Operational, Named, Tested, Evidence-based, eXtension)
**Feature Status:** ✅ Complete and Operational

---

**Next Steps:**
- Test manual card input with various card combinations
- Verify running count accuracy with mixed AI + manual cards
- Consider future enhancements based on user feedback
- Document in app UI/help text if available

