import { Outlet } from 'react-router';
import { Sidebar } from './Sidebar';
import { UserProvider } from '../context/UserContext';

export function Layout() {
  return (
    <UserProvider>
      <div className="flex h-screen overflow-hidden">
        <Sidebar />
        <main className="flex-1 overflow-auto">
          <Outlet />
        </main>
      </div>
    </UserProvider>
  );
}