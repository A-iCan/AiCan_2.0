import React, { useState } from "react";
import { useStoryStore } from '../store/useStoryStore';

export const PromptScreen: React.FC = () => {
  const { 
    prompt, setPrompt, storyLength, setStoryLength, voice, setVoice,
    styleImage, setStyleImage, characterImage, setCharacterImage,
    handleFileChange, handleGenerateStory, setIsAppCodeModalOpen,
    loadFromUrl, isLoadingUrl, urlError
  } = useStoryStore();
  
  const [showUrlInput, setShowUrlInput] = useState(false);
  const [urlValue, setUrlValue] = useState('');

  return (
    <div className="storybook-container prompt-screen">
      {/* NEW: URL Import Option */}
      <div style={{ marginTop: '1rem', borderTop: '1px solid #e0e0e0', paddingTop: '1rem' }}>
        <button
          onClick={() => setShowUrlInput(!showUrlInput)}
          style={{ background: 'transparent', border: '1px solid #ccc', padding: '0.5rem 1rem', borderRadius: '8px', cursor: 'pointer' }}
        >
          {showUrlInput ? '← Back to Story Generation' : '📥 Import from URL'}
        </button>
        {showUrlInput && (
          <div style={{ marginTop: '1rem' }}>
            <input
              type="text"
              value={urlValue}
              onChange={(e) => setUrlValue(e.target.value)}
              placeholder="Enter Gemini Storybook URL..."
              style={{ width: '100%', padding: '0.75rem', borderRadius: '8px', border: '1px solid #ccc', fontSize: '1rem' }}
            />
            <button
              onClick={() => urlValue && loadFromUrl(urlValue)}
              disabled={!urlValue || isLoadingUrl}
              style={{ marginTop: '0.5rem', padding: '0.75rem 2rem', background: '#1a73e8', color: 'white', border: 'none', borderRadius: '8px', cursor: urlValue ? 'pointer' : 'not-allowed', fontSize: '1rem' }}
            >
              {isLoadingUrl ? 'Importing...' : 'Import Story'}
            </button>
            {urlError && (
              <div style={{ marginTop: '0.5rem', padding: '0.75rem', background: '#fee', border: '1px solid #fcc', borderRadius: '8px', color: '#c00' }}>
                Error: {urlError}
              </div>
            )}
          </div>
        )}
      </div>
      <button
        onClick={() => setIsAppCodeModalOpen(true)}
        className="btn btn-tertiary top-right-btn"
        aria-label="Get app code"
        title="Get app code"
      >
        <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="16 18 22 12 16 6"></polyline><polyline points="8 6 2 12 8 18"></polyline></svg>
      </button>

      <h1 className="title">Gemini Storybook</h1>
      <p>Tell me what kind of story you'd like to create, and I'll bring it to life with pictures and sound!</p>
      <textarea
        className="prompt-input"
        rows={3}
        value={prompt}
        onChange={(e) => setPrompt(e.target.value)}
        placeholder="For example: A brave little astronaut who discovers a planet made of candy"
        aria-label="Story prompt input"
      />
      <div className="options-container">
        <div className="option-control">
          <label htmlFor="story-length">Pages:</label>
          <select id="story-length" value={storyLength} onChange={e => setStoryLength(Number(e.target.value))}>
            <option value="3">3</option>
            <option value="5">5</option>
            <option value="7">7</option>
            <option value="10">10</option>
            <option value="12">12</option>
            <option value="15">15</option>
            <option value="18">18</option>
          </select>
        </div>
        <div className="option-control">
          <label htmlFor="voice-select">Voice:</label>
          <select id="voice-select" value={voice} onChange={e => setVoice(e.target.value)}>
            <option value="Kore">Kore (Female)</option>
            <option value="Puck">Puck (Male)</option>
            <option value="Zephyr">Zephyr (Female)</option>
            <option value="Fenrir">Fenrir (Male)</option>
          </select>
        </div>
      </div>
      <div className="reference-images-container">
        <div className="image-uploader">
          <span className="uploader-label">Style Reference (Optional)</span>
          {styleImage ? (
            <div className="image-preview-wrapper">
              <img src={styleImage.dataUrl} alt="Style Preview" className="image-preview" />
              <button onClick={() => setStyleImage(null)} className="remove-image-btn" aria-label="Remove style image">&times;</button>
            </div>
          ) : (
            <label className="file-input-label" htmlFor="style-image-input">
              + Add Style
              <input type="file" id="style-image-input" name="styleImage" accept="image/*" onChange={(e) => handleFileChange(e, setStyleImage)} />
            </label>
          )}
        </div>
        <div className="image-uploader">
          <span className="uploader-label">Character Reference (Optional)</span>
          {characterImage ? (
            <div className="image-preview-wrapper">
              <img src={characterImage.dataUrl} alt="Character Preview" className="image-preview" />
              <button onClick={() => setCharacterImage(null)} className="remove-image-btn" aria-label="Remove character image">&times;</button>
            </div>
          ) : (
            <label className="file-input-label" htmlFor="character-image-input">
              + Add Character
              <input type="file" id="character-image-input" name="characterImage" accept="image/*" onChange={(e) => handleFileChange(e, setCharacterImage)} />
            </label>
          )}
        </div>
      </div>
      <button onClick={handleGenerateStory} disabled={!prompt.trim()} className="btn btn-primary">
        Make my story
      </button>
    </div>
  );
};
