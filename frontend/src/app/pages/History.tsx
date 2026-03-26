import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '../components/Card';
import { Badge } from '../components/Badge';
import { Search, Filter, Calendar } from 'lucide-react';
import { api } from '../lib/api';
import type { HistoryResponse } from '../lib/types';

const filters = ['All Topics', 'Easy', 'Medium', 'Hard', 'Needs Review'];

export function History() {
  const [data, setData] = useState<HistoryResponse | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [activeFilter, setActiveFilter] = useState('All Topics');
  const [showMoreFilters, setShowMoreFilters] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [dateRange, setDateRange] = useState('all');
  const [selectedStatus, setSelectedStatus] = useState('all');

  useEffect(() => {
    api.getHistory().then(setData).catch((err) => setError(err.message));
  }, []);

  const filteredSessions = useMemo(() => {
    const sessions = data?.sessions || [];
    return sessions.filter((s) => {
      const q = searchQuery.toLowerCase();
      const matchesSearch = !q || s.topic.toLowerCase().includes(q) || s.difficulty.toLowerCase().includes(q) || s.date.toLowerCase().includes(q);
      const matchesQuick = activeFilter === 'All Topics' || activeFilter === s.difficulty || (activeFilter === 'Needs Review' && s.status === 'Needs Review');
      const matchesStatus = selectedStatus === 'all' || (selectedStatus === 'completed' ? s.status === 'Completed' : s.status === 'Needs Review');
      return matchesSearch && matchesQuick && matchesStatus && (dateRange === 'all' || true);
    });
  }, [data, searchQuery, activeFilter, dateRange, selectedStatus]);

  return (
    <div className="p-8 max-w-7xl mx-auto">
      <div className="mb-8">
        <h1 className="mb-2">Interview History</h1>
        <p className="text-muted-foreground">View and analyze your past interview sessions</p>
        {error && <p className="text-sm text-red-600 mt-3">Failed to load history: {error}</p>}
      </div>

      <div className="grid grid-cols-4 gap-4 mb-6">
        <Card><div className="p-6 flex flex-col items-start justify-center min-h-[120px]"><div className="flex flex-col justify-center flex-1 w-full"><div className="text-2xl mb-2">{data?.sessions.length ?? 0}</div><div className="text-sm text-muted-foreground leading-tight">Total Sessions</div></div></div></Card>
        <Card><div className="p-6 flex flex-col items-start justify-center min-h-[120px]"><div className="flex flex-col justify-center flex-1 w-full"><div className="text-2xl mb-2 text-emerald-600">{data?.averageScore ?? 0}%</div><div className="text-sm text-muted-foreground leading-tight">Average Score</div></div></div></Card>
        <Card><div className="p-6 flex flex-col items-start justify-center min-h-[120px]"><div className="flex flex-col justify-center flex-1 w-full"><div className="text-2xl mb-2">{data?.averageDuration ?? 0} min</div><div className="text-sm text-muted-foreground leading-tight">Avg Duration</div></div></div></Card>
        <Card><div className="p-6 flex flex-col items-start justify-center min-h-[120px]"><div className="flex flex-col justify-center flex-1 w-full"><div className="text-2xl mb-2">{data?.topicsCovered ?? 0}</div><div className="text-sm text-muted-foreground leading-tight">Topics Covered</div></div></div></Card>
      </div>

      <Card className="mb-6">
        <CardContent className="p-6 pt-8">
          <div className="flex items-center gap-4 mb-4">
            <div className="flex-1 flex items-center gap-3 h-12 px-3 bg-input-background border border-border rounded-lg focus-within:ring-2 focus-within:ring-ring/20">
              <Search className="w-4 h-4 text-muted-foreground flex-shrink-0" />
              <input type="text" placeholder="Search by topic, difficulty, or date..." value={searchQuery} onChange={(e) => setSearchQuery(e.target.value)} className="flex-1 bg-transparent outline-none text-[15px] placeholder:text-muted-foreground" />
            </div>
            <button className="flex items-center justify-center gap-2 px-4 h-12 border border-border rounded-lg hover:bg-accent transition-colors cursor-pointer" onClick={() => setShowMoreFilters(!showMoreFilters)}>
              <Filter className="w-4 h-4" />
              <span className="leading-none">More Filters</span>
            </button>
          </div>

          <div className="flex gap-2 mb-4">
            {filters.map((filter) => (
              <button key={filter} onClick={() => setActiveFilter(filter)} className={`px-3 py-1.5 rounded-lg text-sm transition-colors cursor-pointer ${activeFilter === filter ? 'bg-sidebar-primary text-sidebar-primary-foreground' : 'bg-accent/60 text-muted-foreground hover:bg-accent'}`}>
                {filter}
              </button>
            ))}
          </div>

          {showMoreFilters && (
            <div className="grid grid-cols-2 gap-4 pt-2">
              <div>
                <label className="block text-sm mb-2">Date Range</label>
                <select value={dateRange} onChange={(e) => setDateRange(e.target.value)} className="w-full h-11 px-3 bg-input-background border border-border rounded-lg">
                  <option value="all">All Dates</option>
                  <option value="week">Last Week</option>
                  <option value="month">Last Month</option>
                </select>
              </div>
              <div>
                <label className="block text-sm mb-2">Status</label>
                <select value={selectedStatus} onChange={(e) => setSelectedStatus(e.target.value)} className="w-full h-11 px-3 bg-input-background border border-border rounded-lg">
                  <option value="all">All</option>
                  <option value="completed">Completed</option>
                  <option value="review">Needs Review</option>
                </select>
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>All Sessions</CardTitle>
          <CardDescription>{filteredSessions.length} interview sessions</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-border text-left text-sm text-muted-foreground">
                  <th className="pb-3">Date</th><th className="pb-3">Topic</th><th className="pb-3">Difficulty</th><th className="pb-3">Duration</th><th className="pb-3">Score</th><th className="pb-3">Status</th><th className="pb-3">Actions</th>
                </tr>
              </thead>
              <tbody>
                {filteredSessions.map((session) => (
                  <tr key={session.id} className="border-b border-border/60 last:border-0 text-sm">
                    <td className="py-4"><div className="flex items-start gap-2"><Calendar className="w-4 h-4 mt-0.5 text-muted-foreground" /><div><div>{session.date}</div></div></div></td>
                    <td className="py-4">{session.topic}</td>
                    <td className="py-4"><Badge variant={session.difficulty === 'Easy' ? 'success' : session.difficulty === 'Medium' ? 'warning' : 'danger'}>{session.difficulty}</Badge></td>
                    <td className="py-4">{session.duration}</td>
                    <td className={`py-4 ${session.score >= 80 ? 'text-emerald-600' : session.score >= 60 ? 'text-amber-600' : 'text-red-600'}`}>{session.score}%</td>
                    <td className="py-4"><Badge variant={session.status === 'Needs Review' ? 'danger' : 'info'}>{session.status}</Badge></td>
                    <td className="py-4"><Link to={`/feedback/${session.id}`} className="text-primary hover:underline">View Details</Link></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
