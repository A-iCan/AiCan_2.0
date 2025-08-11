
'use client'

import { useSession, signOut } from 'next-auth/react'

export default function Dashboard() {
  const { data: session } = useSession()

  return (
    <div className="flex flex-col items-center justify-center min-h-screen py-2">
      <h1 className="text-4xl font-bold">Dashboard</h1>
      {session ? (
        <div className="mt-8">
          <p>Welcome, {session.user?.name || session.user?.email}!</p>
          <button
            onClick={() => signOut()}
            className="mt-4 px-4 py-2 font-bold text-white bg-blue-500 rounded hover:bg-blue-700"
          >
            Sign out
          </button>
        </div>
      ) : (
        <p>You are not signed in.</p>
      )}
    </div>
  )
}
