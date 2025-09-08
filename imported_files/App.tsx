import React from 'react';
import ChatInterface from './components/ChatInterface';

const App: React.FC = () => {
  return (
    <div className="h-screen w-screen overflow-hidden bg-gray-200 flex items-center justify-center p-0">
      {/* Subtle background gradient */}
      <div className="absolute inset-0 bg-gradient-to-br from-gray-50 via-gray-100 to-gray-200"></div>

      {/* This container mimics a device frame, full screen on mobile, constrained on desktop */}
      <div className="relative h-full w-full md:h-[95%] md:max-h-[890px] md:max-w-[430px] md:rounded-[50px] shadow-2xl overflow-hidden border-8 border-gray-900 bg-gray-900">
          <main className="h-full w-full flex flex-col justify-end bg-white">
              {/* This is the background of the app screen, e.g., wallpaper */}
              <div className="absolute inset-0 bg-cover bg-center" style={{backgroundImage: "url('https://images.unsplash.com/photo-1593335937233-900028e46599?q=80&w=2000&auto=format&fit=crop')"}}></div>
              <ChatInterface />
          </main>
      </div>
    </div>
  );
};

export default App;
