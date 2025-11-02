// Tu Orchestrator API Integration
// Provides cloud access to Tu orchestrator framework

import { NextApiRequest, NextApiResponse } from 'next'
import { spawn, exec } from 'child_process'
import { promisify } from 'util'

const execAsync = promisify(exec)

// Tu orchestrator path
const TU_PATH = process.env.TU_PATH || '/Users/nguythe/AiCan_2.0/aican-dev/bin/tu'

interface TuResponse {
  success: boolean
  output?: string
  error?: string
  timestamp: string
  command: string
}

export default async function handler(
  req: NextApiRequest,
  res: NextApiResponse<TuResponse>
) {
  const { command } = req.query
  const tuCommand = Array.isArray(command) ? command.join(' ') : command || 'help'
  
  // Log the request
  console.log(`[${new Date().toISOString()}] Tu API called: ${tuCommand}`)
  
  try {
    // Security: Only allow specific commands
    const allowedCommands = [
      'help', 'version', 'list', 'status', 'health',
      'run validation', 'run agents status', 'test framework',
      'deploy vercel'
    ]
    
    const isAllowed = allowedCommands.some(allowed => 
      tuCommand.startsWith(allowed) || tuCommand === allowed
    )
    
    if (!isAllowed) {
      return res.status(400).json({
        success: false,
        error: `Command not allowed: ${tuCommand}`,
        timestamp: new Date().toISOString(),
        command: tuCommand
      })
    }
    
    // Execute Tu orchestrator command
    const fullCommand = `${TU_PATH} ${tuCommand}`
    console.log(`Executing: ${fullCommand}`)
    
    const { stdout, stderr } = await execAsync(fullCommand, {
      timeout: 30000, // 30 second timeout
      cwd: process.env.TU_ROOT_DIR || '/Users/nguythe/AiCan_2.0/aican-dev'
    })
    
    // Return successful response
    return res.status(200).json({
      success: true,
      output: stdout,
      error: stderr || undefined,
      timestamp: new Date().toISOString(),
      command: tuCommand
    })
    
  } catch (error: any) {
    console.error(`Tu command failed:`, error)
    
    return res.status(500).json({
      success: false,
      error: error.message || 'Tu orchestrator command failed',
      timestamp: new Date().toISOString(),
      command: tuCommand
    })
  }
}

// Increase timeout for long-running operations
export const config = {
  api: {
    responseLimit: false,
    bodyParser: {
      sizeLimit: '1mb',
    },
  },
}