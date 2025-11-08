import React from 'react';
import { useStoryStore } from '../store/useStoryStore';
import { fileContents, TABS } from '../utils/sourceCode';

export const AppCodeModal: React.FC = () => {
  const { 
    activeCodeTab, setActiveCodeTab, appCodeCopyText, 
    handleCopyAppCode, setIsAppCodeModalOpen,
    handleDownloadCode, isDownloadingCode
  } = useStoryStore();

  return (
    <div className="modal-overlay" onClick={() => setIsAppCodeModalOpen(false)}>
        <div className="modal-content" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
                <h2>App Source Code</h2>
                <button onClick={() => setIsAppCodeModalOpen(false)} className="close-modal-btn">&times;</button>
            </div>
            <div className="modal-body">
                <div className="modal-tabs">
                    {TABS.map(tab => (
                      <button 
                        key={tab}
                        className={`modal-tab ${activeCodeTab === tab ? 'active' : ''}`} 
                        onClick={() => setActiveCodeTab(tab)}
                      >
                        {tab}
                      </button>
                    ))}
                </div>
                <pre><code>{fileContents[activeCodeTab as keyof typeof fileContents]}</code></pre>
            </div>
            <div className="modal-footer" style={{ justifyContent: 'space-between' }}>
                <button onClick={handleCopyAppCode} className="btn btn-secondary">{appCodeCopyText}</button>
                <button onClick={handleDownloadCode} className="btn btn-primary" disabled={isDownloadingCode}>
                  {isDownloadingCode ? 'Zipping...' : 'Download All Code'}
                </button>
            </div>
        </div>
    </div>
  );
};
