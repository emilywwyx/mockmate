import { Link, useLocation } from 'react-router';
import { LayoutDashboard, Play, History, BookOpen, Settings } from 'lucide-react';
import { useUser } from '../context/UserContext';

const navigation = [
  { name: 'Dashboard', href: '/', icon: LayoutDashboard },
  { name: 'Start Interview', href: '/start', icon: Play },
  { name: 'History', href: '/history', icon: History },
  { name: 'Review', href: '/review', icon: BookOpen },
  { name: 'Settings', href: '/settings', icon: Settings },
];

export function Sidebar() {
  const location = useLocation();
  const { userName, userEmail } = useUser();
  
  return (
    <aside className="w-64 bg-sidebar border-r border-sidebar-border flex flex-col">
      <div className="p-6">
        <h1 className="text-xl tracking-tight">Interview Coder AI</h1>
      </div>
      
      <nav className="flex-1 px-3 space-y-1">
        {navigation.map((item) => {
          const isActive = location.pathname === item.href;
          const Icon = item.icon;
          
          return (
            <Link
              key={item.name}
              to={item.href}
              className={`flex items-center gap-3 px-3 py-2 rounded-lg transition-colors ${
                isActive
                  ? 'bg-sidebar-primary text-sidebar-primary-foreground'
                  : 'text-sidebar-foreground hover:bg-sidebar-accent hover:text-sidebar-accent-foreground'
              }`}
            >
              <Icon className="w-5 h-5" />
              <span>{item.name}</span>
            </Link>
          );
        })}
      </nav>
      
      <div className="p-4 border-t border-sidebar-border">
        <div className="flex items-center gap-3 px-2">
          <div className="w-8 h-8 rounded-full bg-primary text-primary-foreground flex items-center justify-center">
            <span>{userName.charAt(0).toUpperCase()}</span>
          </div>
          <div className="flex-1">
            <div className="text-sm">{userName}</div>
            <div className="text-xs text-muted-foreground">{userEmail}</div>
          </div>
        </div>
      </div>
    </aside>
  );
}