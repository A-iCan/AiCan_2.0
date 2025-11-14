import { useState } from 'react';

export default function ProducerConsole() {
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [audioUrl, setAudioUrl] = useState('');
  const [transcriptEN, setTranscriptEN] = useState('');
  const [transcriptVI, setTranscriptVI] = useState('');
  const [generatedSnippet, setGeneratedSnippet] = useState('');

  async function handleGenerate() {
    // Construct a JSON object representing the episode. In a full
    // implementation this data could be sent to an API for publishing.
    const episode = {
      guid: `aio-${Date.now()}`,
      title,
      description,
      enclosure: {
        url: audioUrl,
        type: 'audio/mp4'
      },
      transcripts: [
        { url: transcriptEN, language: 'en', type: 'text/vtt' },
        { url: transcriptVI, language: 'vi', type: 'text/vtt' }
      ]
    };
    setGeneratedSnippet(JSON.stringify(episode, null, 2));
  }

  return (
    <main className="container mx-auto p-4">
      <h1 className="text-2xl font-bold mb-4">Ai/O Producer Console</h1>
      <div className="space-y-4">
        <div>
          <label className="block mb-1 font-medium">Episode Title</label>
          <input
            className="w-full border rounded p-2"
            value={title}
            onChange={e => setTitle(e.target.value)}
            placeholder="Enter episode title"
          />
        </div>
        <div>
          <label className="block mb-1 font-medium">Description</label>
          <textarea
            className="w-full border rounded p-2"
            rows={4}
            value={description}
            onChange={e => setDescription(e.target.value)}
            placeholder="Enter episode description"
          />
        </div>
        <div>
          <label className="block mb-1 font-medium">Audio URL</label>
          <input
            className="w-full border rounded p-2"
            value={audioUrl}
            onChange={e => setAudioUrl(e.target.value)}
            placeholder="https://example.com/audio.m4a"
          />
        </div>
        <div>
          <label className="block mb-1 font-medium">Transcript (English) URL</label>
          <input
            className="w-full border rounded p-2"
            value={transcriptEN}
            onChange={e => setTranscriptEN(e.target.value)}
            placeholder="https://example.com/en.vtt"
          />
        </div>
        <div>
          <label className="block mb-1 font-medium">Transcript (Vietnamese) URL</label>
          <input
            className="w-full border rounded p-2"
            value={transcriptVI}
            onChange={e => setTranscriptVI(e.target.value)}
            placeholder="https://example.com/vi.vtt"
          />
        </div>
        <button
          className="bg-blue-600 text-white px-4 py-2 rounded"
          onClick={handleGenerate}
        >
          Generate JSON
        </button>
        {generatedSnippet && (
          <div className="mt-4">
            <h2 className="font-semibold mb-2">Generated Episode JSON</h2>
            <pre className="bg-gray-100 p-2 rounded overflow-x-auto">
              {generatedSnippet}
            </pre>
          </div>
        )}
      </div>
    </main>
  );
}
export default ProducerConsole;
