import React, { useState, useEffect } from 'react';
import { Flight } from '../types';
import { ClockIcon, CheckCircleIcon, ChevronDownIcon, BellIcon, CheckIcon, ArrowRightIcon } from './IconComponents';
import PriceAlertModal from './PriceAlertModal';

interface FlightCardProps {
  flight: Flight;
}

const PricePrediction: React.FC<{ prediction: Flight['pricePrediction']}> = ({ prediction }) => {
    const isBuyNow = prediction.recommendation === 'Buy Now';
    const textColor = isBuyNow ? 'text-green-600' : 'text-orange-600';
    const Icon = isBuyNow ? CheckCircleIcon : ClockIcon;

    return (
        <div className={`flex items-center space-x-1.5 text-xs ${textColor}`}>
            <Icon className="w-3.5 h-3.5 flex-shrink-0" />
            <p className="font-medium leading-tight">
                <span className="font-bold">{prediction.recommendation}:</span> {prediction.advice}
            </p>
        </div>
    )
}

const FlightCard: React.FC<FlightCardProps> = ({ flight }) => {
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [isAlertSet, setIsAlertSet] = useState(false);
  const storageKey = 'priceAlerts';

  useEffect(() => {
    try {
        const existingAlertsRaw = localStorage.getItem(storageKey);
        if (existingAlertsRaw) {
            const existingAlerts = JSON.parse(existingAlertsRaw);
            if (existingAlerts[flight.id]) {
                setIsAlertSet(true);
            }
        }
    } catch (error) {
        console.error("Failed to read from localStorage:", error);
    }
  }, [flight.id]);

  const handleSetAlert = (details: { email: string; price: number }) => {
    try {
        const existingAlertsRaw = localStorage.getItem(storageKey);
        const existingAlerts = existingAlertsRaw ? JSON.parse(existingAlertsRaw) : {};

        const newAlerts = {
            ...existingAlerts,
            [flight.id]: {
                ...details,
                flightSummary: `${flight.airline} ${flight.flightNumber} from ${flight.from.code} to ${flight.to.code}`
            }
        };

        localStorage.setItem(storageKey, JSON.stringify(newAlerts));
        setIsAlertSet(true);
        setIsModalOpen(false);
    } catch (error) {
        console.error("Failed to write to localStorage:", error);
    }
  };

  return (
    <>
      <div className="bg-white rounded-2xl shadow-sm overflow-hidden transition-shadow hover:shadow-lg w-full border border-gray-200/80">
        <div className="p-4">
          <div className="flex justify-between items-start mb-4">
            <div className="flex items-center space-x-3">
              <img src={flight.airlineLogoUrl} alt={`${flight.airline} logo`} className="h-10 w-10 object-contain rounded-lg border border-gray-200 p-0.5 bg-white" />
              <div>
                <p className="font-semibold text-gray-900">{flight.airline}</p>
                <p className="text-xs text-gray-500">{flight.flightNumber}</p>
              </div>
            </div>
            <div className="text-right flex-shrink-0 pl-2">
              <p className="text-xl font-bold text-gray-900">${flight.price}</p>
              <p className="text-xs text-gray-500">per person</p>
            </div>
          </div>

          <div className="flex items-center justify-between text-gray-800 my-4">
            <div className="text-left">
              <p className="text-2xl font-semibold">{flight.from.time}</p>
              <p className="text-sm font-medium text-gray-600">{flight.from.code}</p>
            </div>

            <div className="flex-1 px-4 flex items-center">
               <div className="w-full border-t border-gray-300 border-dashed relative">
                  <ArrowRightIcon className="absolute right-0 top-1/2 -translate-y-1/2 text-gray-400 w-4 h-4"/>
               </div>
            </div>

            <div className="text-right">
              <p className="text-2xl font-semibold">{flight.to.time}</p>
              <p className="text-sm font-medium text-gray-600">{flight.to.code}</p>
            </div>
          </div>
           <div className="text-center text-xs text-gray-500 mb-4 -mt-2 tracking-wide">
                {flight.stops === 0 ? 'Direct' : `${flight.stops} Stop${flight.stops > 1 ? 's' : ''}`} &middot; {flight.duration}
            </div>

          {flight.pricePrediction && (
            <div className="bg-gray-100 rounded-lg p-2.5 mb-4">
              <PricePrediction prediction={flight.pricePrediction} />
            </div>
          )}

          <div className="flex items-center gap-2">
            <button
                onClick={() => setIsModalOpen(true)}
                disabled={isAlertSet}
                className={`flex-1 flex items-center justify-center gap-2 font-semibold py-2.5 px-4 rounded-full transition-colors text-sm ${
                    isAlertSet
                    ? 'bg-gray-200 text-gray-500 cursor-default'
                    : 'bg-gray-200 text-blue-600 hover:bg-gray-300'
                }`}
            >
                {isAlertSet ? <CheckIcon className="w-4 h-4"/> : <BellIcon className="w-4 h-4"/>}
                {isAlertSet ? 'Alert Is Set' : 'Set Price Alert'}
            </button>
            <button className="flex-1 bg-blue-500 text-white font-semibold py-2.5 px-5 rounded-full hover:bg-blue-600 transition-colors text-sm">
                Select
            </button>
          </div>
        </div>
      </div>
      {isModalOpen && <PriceAlertModal flight={flight} onClose={() => setIsModalOpen(false)} onSetAlert={handleSetAlert} />}
    </>
  );
};

export default FlightCard;
