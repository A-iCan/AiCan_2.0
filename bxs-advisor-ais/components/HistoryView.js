// components/HistoryView.js

import { getHistory, clearHistory, exportHistory } from '../services/historyService.js';

export function createHistoryView() {
  const historyView = document.createElement('div');
  historyView.id = 'historyView';
  historyView.className = 'bg-gray-800 rounded p-4 mb-4';
  historyView.innerHTML = `
    <div class="flex justify-between items-center mb-4">
      <h2 class="text-lg font-semibold">Analysis History</h2>
      <div>
        <input type="text" id="historySearch" placeholder="Filter by cards (e.g., AS, KD)" class="px-2 py-1 bg-gray-700 rounded border border-gray-600 focus:outline-none focus:border-blue-500">
        <button id="exportHistoryBtn" class="px-3 py-1 bg-blue-600 hover:bg-blue-500 rounded ml-2">Export JSON</button>
        <button id="clearHistoryBtn" class="px-3 py-1 bg-red-700 hover:bg-red-600 rounded ml-2">Clear History</button>
      </div>
    </div>
    <div id="historyList" class="space-y-4"></div>
  `;

  const historyList = historyView.querySelector('#historyList');
  const exportHistoryBtn = historyView.querySelector('#exportHistoryBtn');
  const clearHistoryBtn = historyView.querySelector('#clearHistoryBtn');
  const searchInput = historyView.querySelector('#historySearch');

  exportHistoryBtn.addEventListener('click', () => {
    exportHistory();
  });

  clearHistoryBtn.addEventListener('click', async () => {
    if (confirm('Are you sure you want to clear all history? This cannot be undone.')) {
      await clearHistory();
      renderHistory();
    }
  });

  searchInput.addEventListener('input', () => {
    renderHistory();
  });

  async function renderHistory() {
    const history = await getHistory();
    const searchTerm = searchInput.value.toLowerCase();

    const filteredHistory = history.filter(item => {
        if (!searchTerm) return true;
        const allCards = [...item.yourCards, ...item.top, ...item.mid, ...item.bot];
        const cardStrings = allCards.map(c => `${c.r}${c.s}`.toLowerCase());
        return cardStrings.some(cs => cs.includes(searchTerm));
    });

    if (filteredHistory.length === 0) {
      historyList.innerHTML = '<p class="text-gray-400">No matching history found.</p>';
      return;
    }

    historyList.innerHTML = filteredHistory.map((item, index) => `
      <div class="bg-gray-900 rounded p-3">
        <div class="flex justify-between items-center">
          <p class="text-sm text-gray-400">
            <strong>Analysis #${history.length - index}</strong> - ${new Date(item.timestamp).toLocaleString()}
          </p>
          <button class="px-2 py-1 text-xs bg-gray-700 hover:bg-gray-600 rounded" data-index="${index}">Review</button>
        </div>
        <div class="mt-2 hidden" id="history-details-${index}">
          <!-- Detailed view will be rendered here on review -->
        </div>
      </div>
    `).join('');
  }

  historyList.addEventListener('click', (event) => {
    if (event.target.tagName === 'BUTTON' && event.target.dataset.index) {
      const index = event.target.dataset.index;
      const details = historyList.querySelector(`#history-details-${index}`);
      if (details.classList.contains('hidden')) {
        renderHistoryDetails(index, details);
        details.classList.remove('hidden');
        event.target.textContent = 'Hide';
      } else {
        details.classList.add('hidden');
        event.target.textContent = 'Review';
      }
    }
  });

  async function renderHistoryDetails(index, container) {
    const history = await getHistory();
    const item = history[index];
    container.innerHTML = `
        <div class="grid grid-cols-1 md:grid-cols-3 gap-3 mt-3">
            <div>
                <div class="text-sm text-gray-400">Your Cards</div>
                <div class="mt-2 flex flex-wrap gap-2">${item.yourCards.map(c => showCardPill(c)).join('')}</div>
            </div>
        </div>
      <div class="grid grid-cols-1 md:grid-cols-3 gap-3 mt-3">
        <div class="bg-gray-800 rounded p-3">
          <div class="text-sm text-gray-400">Top (3 cards)</div>
          <div class="mt-2 flex flex-wrap gap-2">${item.top.map(c => showCardPill(c)).join('')}</div>
        </div>
        <div class="bg-gray-800 rounded p-3">
          <div class="text-sm text-gray-400">Middle (5 cards)</div>
          <div class="mt-2 flex flex-wrap gap-2">${item.mid.map(c => showCardPill(c)).join('')}</div>
        </div>
        <div class="bg-gray-800 rounded p-3">
          <div class="text-sm text-gray-400">Bottom (5 cards)</div>
          <div class="mt-2 flex flex-wrap gap-2">${item.bot.map(c => showCardPill(c)).join('')}</div>
        </div>
      </div>
      <p class="text-sm text-gray-400 mt-2">Score: ${item.score}</p>
    `;
  }

  function showCardPill(c) {
    const SUITS = [{k:"S", sym:"♠"}, {k:"H", sym:"♥"}, {k:"D", sym:"♦"}, {k:"C", sym:"♣"}];
    const sym = SUITS.find(x=>x.k===c.s)?.sym ?? c.s;
    const color = (c.s==="H"||c.s==="D") ? "text-red-300 border-red-500" : "text-gray-200 border-gray-400";
    return `<span class="px-2 py-1 border ${color} rounded font-mono">${c.r}${sym}</span>`;
  }

  historyView.renderHistory = renderHistory;

  return historyView;
}
