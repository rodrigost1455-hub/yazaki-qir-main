import { Outlet } from 'react-router-dom'
import Sidebar from './Sidebar'
import TopBar from './TopBar'

export default function Layout() {
  return (
    <div className="min-h-screen bg-background text-on-background">
      <TopBar />
      <Sidebar />
      <main className="ml-64 pt-16">
        <Outlet />
      </main>
    </div>
  )
}
