import { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '../components/Card';
import { Button } from '../components/Button';
import { Badge } from '../components/Badge';
import { Play, RotateCcw, BookOpen, TrendingUp, Target, Code2, CheckCircle2 } from 'lucide-react';
import { useUser } from '../context/UserContext';
import { api } from '../lib/api';
import type { DashboardResponse } from '../lib/types';

export function Dashboard() {
  const { userName } = useUser();
  const navigate = useNavigate();
  const [data, setData] = useState<DashboardResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getDashboard().then(setData).catch((err) => setError(err.message));
  }, []);

  const stats = useMemo(() => {
    if (!data) {
      return [
        { label: 'Total Sessions', value: '—', icon: CheckCircle2 },
        { label: 'Questions Practiced', value: '—', icon: Code2 },
        { label: 'Topics Covered', value: '—', icon: Target },
        { label: 'Weakest Topic', value: '—', icon: TrendingUp, highlight: true },
      ];
    }
    return [
      { label: 'Total Sessions', value: String(data.totalSessions), icon: CheckCircle2 },
      { label: 'Questions Practiced', value: String(data.questionsPracticed), icon: Code2 },
      { label: 'Topics Covered', value: String(data.topicsCovered), icon: Target },
      { label: 'Weakest Topic', value: data.weakestTopic, icon: TrendingUp, highlight: true },
    ];
  }, [data]);

  const continueLast = () => {
    const latest = data?.recentSessions?.[0];
    if (latest) navigate(`/feedback/${latest.id}`);
  };

  return (
    <div className="p-8 max-w-7xl mx-auto">
      <div className="mb-8">
        <h1 className="mb-2">Welcome back, {userName}</h1>
        <p className="text-muted-foreground">Ready to practice your coding interviews?</p>
        {error && <p className="text-sm text-red-600 mt-3">Failed to load dashboard: {error}</p>}
      </div>

      <div className="grid grid-cols-3 gap-4 mb-8">
        <Link to="/start">
          <Card hover className="cursor-pointer h-full">
            <div className="p-6 flex items-center gap-4">
              <div className="w-12 h-12 rounded-lg bg-primary/10 flex items-center justify-center flex-shrink-0">
                <Play className="w-6 h-6 text-primary" />
              </div>
              <div className="flex-1 flex flex-col justify-center">
                <h3 className="leading-tight mb-1">Start Interview</h3>
                <p className="text-sm text-muted-foreground leading-tight">Begin a new mock session</p>
              </div>
            </div>
          </Card>
        </Link>

        <Card hover className="cursor-pointer" onClick={continueLast}>
          <div className="p-6 flex items-center gap-4">
            <div className="w-12 h-12 rounded-lg bg-blue-50 flex items-center justify-center flex-shrink-0">
              <RotateCcw className="w-6 h-6 text-blue-600" />
            </div>
            <div className="flex-1 flex flex-col justify-center">
              <h3 className="leading-tight mb-1">Continue Last Session</h3>
              <p className="text-sm text-muted-foreground leading-tight">Resume where you left off</p>
            </div>
          </div>
        </Card>

        <Link to="/review">
          <Card hover className="cursor-pointer h-full">
            <div className="p-6 flex items-center gap-4">
              <div className="w-12 h-12 rounded-lg bg-amber-50 flex items-center justify-center flex-shrink-0">
                <BookOpen className="w-6 h-6 text-amber-600" />
              </div>
              <div className="flex-1 flex flex-col justify-center">
                <h3 className="leading-tight mb-1">Review Mistakes</h3>
                <p className="text-sm text-muted-foreground leading-tight">Learn from past errors</p>
              </div>
            </div>
          </Card>
        </Link>
      </div>

      <div className="grid grid-cols-4 gap-4 mb-8">
        {stats.map((stat) => {
          const Icon = stat.icon;
          return (
            <Card key={stat.label}>
              <div className="p-6 flex flex-col items-start justify-center min-h-[140px]">
                <div className="flex items-center justify-between w-full mb-4">
                  <Icon className="w-5 h-5 text-muted-foreground" />
                  {stat.highlight && <Badge variant="warning">Needs work</Badge>}
                </div>
                <div className="flex flex-col justify-center flex-1 w-full">
                  <div className="text-2xl mb-2">{stat.value}</div>
                  <div className="text-sm text-muted-foreground leading-tight">{stat.label}</div>
                </div>
              </div>
            </Card>
          );
        })}
      </div>

      <div className="grid grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Recent Activity</CardTitle>
            <CardDescription>Your latest interview sessions</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {(data?.recentSessions || []).map((session) => (
                <div key={session.id} className="flex items-center justify-between py-2 border-b border-border last:border-0">
                  <div className="flex-1">
                    <div className="flex items-center gap-2 mb-1">
                      <span>{session.topic}</span>
                      <Badge variant={session.difficulty === 'Easy' ? 'success' : session.difficulty === 'Medium' ? 'warning' : 'danger'}>
                        {session.difficulty}
                      </Badge>
                    </div>
                    <div className="text-sm text-muted-foreground">{session.date}</div>
                  </div>
                  <div className="text-right">
                    <div className={`text-lg ${session.score >= 80 ? 'text-emerald-600' : session.score >= 60 ? 'text-amber-600' : 'text-red-600'}`}>{session.score}%</div>
                  </div>
                </div>
              ))}
            </div>
            <Link to="/history">
              <Button variant="ghost" className="w-full mt-4">View All Sessions</Button>
            </Link>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Progress by Topic</CardTitle>
            <CardDescription>Your performance across different areas</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {(data?.topicProgress || []).map((topic) => (
                <div key={topic.topic}>
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm">{topic.topic}</span>
                    <span className="text-sm text-muted-foreground">{topic.sessions} sessions · {topic.avgScore}% avg</span>
                  </div>
                  <div className="w-full bg-secondary rounded-full h-2">
                    <div className={`h-2 rounded-full ${topic.avgScore >= 80 ? 'bg-emerald-500' : topic.avgScore >= 60 ? 'bg-amber-500' : 'bg-red-500'}`} style={{ width: `${topic.avgScore}%` }} />
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>

      <Card className="mt-6">
        <CardHeader>
          <CardTitle>Recommended Next Steps</CardTitle>
          <CardDescription>Based on your recent performance</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            {(data?.recommendedNextSteps || []).map((item, index) => (
              <div key={index} className="flex items-start gap-3 p-3 bg-accent/50 rounded-lg">
                {index === 0 ? <TrendingUp className="w-5 h-5 text-primary mt-0.5" /> : <Target className="w-5 h-5 text-primary mt-0.5" />}
                <div>
                  <div className="text-sm">{item}</div>
                  <div className="text-xs text-muted-foreground">Suggested by your recent sessions</div>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
