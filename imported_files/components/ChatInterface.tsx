import React, { useState, useEffect, useRef } from 'react';
import { Message as MessageType } from '../types';
import Message from './Message';
import ChatInput from './ChatInput';
import { generateResponse } from '../services/geminiService';
import SuggestionChip from './SuggestionChip';

const ChatInterface: React.FC = () => {
  const [messages, setMessages] = useState<MessageType[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // Initial greeting from AI
    setIsLoading(true);
    setTimeout(() => {
        const initialMessage: MessageType = {
            id: 'init-1',
            sender: 'ai',
            text: "Hello! I'm your expert travel agent. Where are you looking to fly to today?",
            suggestions: ["Find flights to Tokyo arriving by 2pm tomorrow", "What are the cheapest flights to Europe next month?", "Flights from SFO to LAX this weekend"],
            timestamp: new Date().toISOString()
        };
        setMessages([initialMessage]);
        setIsLoading(false);
    }, 1000);
  }, []);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, isLoading]);

  const handleSendMessage = async (text: string) => {
    if (!text.trim()) return;

    const userMessage: MessageType = {
      id: `user-${Date.now()}`,
      sender: 'user',
      text,
      timestamp: new Date().toISOString(),
    };

    setMessages(prev => [...prev.map(m => ({...m, suggestions: []})), userMessage]);
    setIsLoading(true);

    try {
      const aiResponse = await generateResponse(text);
      setMessages(prev => [...prev, aiResponse]);
    } catch (error) {
      console.error("Failed to get AI response:", error);
      const errorMessage: MessageType = {
        id: `err-${Date.now()}`,
        sender: 'ai',
        text: "I'm sorry, I seem to be having some trouble connecting. Please try again in a moment.",
        timestamp: new Date().toISOString(),
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const lastMessage = messages[messages.length - 1];

  return (
    <div className="bg-white/70 backdrop-blur-2xl rounded-t-3xl shadow-2xl flex flex-col h-[95%] max-h-[820px]">
       <div className="flex-shrink-0 flex justify-center pt-4 pb-2">
          <div className="w-10 h-1.5 bg-gray-300 rounded-full"></div>
      </div>
      <div ref={scrollRef} className="flex-1 overflow-y-auto p-4 md:p-6 space-y-4 md:space-y-6">
        {messages.map((msg) => (
          <Message key={msg.id} message={msg} />
        ))}
        {isLoading && <Message message={{ id: 'loading', sender: 'ai', text: '...', timestamp: new Date().toISOString() }} isLoading={true} />}
      </div>
       {lastMessage?.suggestions && lastMessage.suggestions.length > 0 && !isLoading && (
        <div className="px-4 pb-2 flex overflow-x-auto gap-2 justify-start">
            {lastMessage.suggestions.map((suggestion, index) => (
                <SuggestionChip key={index} text={suggestion} onClick={() => handleSendMessage(suggestion)} />
            ))}
        </div>
      )}
      <ChatInput onSendMessage={handleSendMessage} isLoading={isLoading} />
    </div>
  );
};

export default ChatInterface;
