interface Props {
  onShowBookings: () => void
}

export function Header({ onShowBookings }: Props) {
  return (
    <header className="bg-white shadow-sm border-b">
      <div className="container mx-auto px-4 py-4">
        <div className="flex justify-between items-center">
          <div className="flex items-center gap-2">
            <span className="text-2xl font-bold text-primary-600">AiCan Fly</span>
            <span className="text-sm bg-green-100 text-green-800 px-2 py-1 rounded">
              Production Ready
            </span>
          </div>
          <nav className="flex items-center gap-4">
            <button
              onClick={onShowBookings}
              className="px-4 py-2 text-gray-600 hover:text-gray-900"
            >
              My Bookings
            </button>
            <button className="px-4 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700">
              Sign In
            </button>
          </nav>
        </div>
      </div>
    </header>
  )
}