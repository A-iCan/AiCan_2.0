'use client'

import { useState } from 'react'
import { RefreshCw, Database, CheckCircle, AlertCircle } from 'lucide-react'

interface NotionSyncProps {
  projectId: string | null
}

export function NotionSync({ projectId }: NotionSyncProps) {
  const [isSyncing, setIsSyncing] = useState(false)
  const [lastSync, setLastSync] = useState<Date | null>(null)
  const [syncStatus, setSyncStatus] = useState<'idle' | 'success' | 'error'>('idle')

  const handleSync = async () => {
    if (!projectId) return
    
    setIsSyncing(true)
    setSyncStatus('idle')
    
    try {
      const response = await fetch('/api/notion/sync', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ projectId })
      })
      
      if (response.ok) {
        setSyncStatus('success')
        setLastSync(new Date())
      } else {
        setSyncStatus('error')
      }
    } catch (error) {
      console.error('Notion sync failed:', error)
      setSyncStatus('error')
    } finally {
      setIsSyncing(false)
      setTimeout(() => setSyncStatus('idle'), 3000)
    }
  }

  return (
    <div className="bg-slate-800/50 backdrop-blur rounded-2xl p-6">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <Database className="w-5 h-5 text-purple-400" />
          <h3 className="text-lg font-semibold text-white">Notion Sync</h3>
        </div>
        {syncStatus === 'success' && <CheckCircle className="w-5 h-5 text-green-400" />}
        {syncStatus === 'error' && <AlertCircle className="w-5 h-5 text-red-400" />}
      </div>
      
      <div className="space-y-3">
        <button
          onClick={handleSync}
          disabled={!projectId || isSyncing}
          className={`
            w-full flex items-center justify-center gap-2 py-2 px-4 rounded-lg font-medium transition-all
            ${projectId && !isSyncing
              ? 'bg-purple-600 hover:bg-purple-700 text-white'
              : 'bg-slate-700 text-gray-400 cursor-not-allowed'
            }
          `}
        >
          <RefreshCw className={`w-4 h-4 ${isSyncing ? 'animate-spin' : ''}`} />
          {isSyncing ? 'Syncing...' : 'Sync with Notion'}
        </button>
        
        {lastSync && (
          <p className="text-xs text-gray-400 text-center">
            Last synced: {lastSync.toLocaleTimeString()}
          </p>
        )}
        
        {!projectId && (
          <p className="text-xs text-gray-500 text-center">
            Select a project to enable sync
          </p>
        )}
      </div>
    </div>
  )
}