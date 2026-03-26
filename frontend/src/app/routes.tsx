import { createBrowserRouter } from 'react-router';
import { Layout } from './components/Layout';
import { Dashboard } from './pages/Dashboard';
import { StartInterview } from './pages/StartInterview';
import { LiveInterview } from './pages/LiveInterview';
import { InterviewFeedback } from './pages/InterviewFeedback';
import { History } from './pages/History';
import { Review } from './pages/Review';
import { Settings } from './pages/Settings';

export const router = createBrowserRouter([
  {
    path: '/',
    Component: Layout,
    children: [
      { index: true, Component: Dashboard },
      { path: 'start', Component: StartInterview },
      { path: 'interview/:id', Component: LiveInterview },
      { path: 'feedback/:id', Component: InterviewFeedback },
      { path: 'history', Component: History },
      { path: 'review', Component: Review },
      { path: 'settings', Component: Settings },
    ],
  },
]);
