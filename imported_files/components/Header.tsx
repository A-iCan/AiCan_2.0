
import React from 'react';
import { MapPinIcon } from './IconComponents';

const Header: React.FC = () => {
  return (
    <header className="absolute top-0 left-0 right-0 z-10 p-4">
      <div className="max-w-md mx-auto bg-white dark:bg-slate-800 shadow-lg rounded-full">
        <div className="flex items-center justify-center h-14 px-4">
          <div className="flex items-center space-x-3">
            <MapPinIcon className="h-6 w-6 text-blue-500" />
            <h1 className="text-xl font-semibold text-gray-800 dark:text-white">
              AiCan Fly
            </h1>
          </div>
        </div>
      </div>
    </header>
  );
};

export default Header;
