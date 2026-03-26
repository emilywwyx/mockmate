import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '../components/Card';
import { Button } from '../components/Button';
import { Badge } from '../components/Badge';
import { RotateCcw, AlertTriangle, TrendingDown, Target } from 'lucide-react';
import { api } from '../lib/api';
import type { ReviewResponse } from '../lib/types';

export function Review() {
  const [data, setData] = useState<ReviewResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    api.getReview().then(setData).catch((err) => setError(err.message));
  }, []);

  const getScoreColor = (score: number) => score >= 80 ? 'text-emerald-600' : score >= 60 ? 'text-amber-600' : 'text-red-600';
  const getPriorityColor = (priority: string) => priority === 'High' ? 'danger' : priority === 'Medium' ? 'warning' : 'info';

  return (
    <div className="p-8 max-w-7xl mx-auto">
      <div className="mb-8">
        <h1 className="mb-2">Review & Improve</h1>
        <p className="text-muted-foreground">Focus on areas that need attention</p>
        {error && <p className="text-sm text-red-600 mt-3">Failed to load review: {error}</p>}
      </div>

      <div className="grid grid-cols-4 gap-4 mb-6">
        <Card><div className="p-6 flex flex-col items-start justify-center min-h-[140px]"><div className="flex items-center justify-between w-full mb-4"><AlertTriangle className="w-5 h-5 text-red-600" /></div><div className="flex flex-col justify-center flex-1 w-full"><div className="text-2xl mb-2">{data?.flaggedQuestions.length ?? 0}</div><div className="text-sm text-muted-foreground leading-tight">Questions to Review</div></div></div></Card>
        <Card><div className="p-6 flex flex-col items-start justify-center min-h-[140px]"><div className="flex items-center justify-between w-full mb-4"><TrendingDown className="w-5 h-5 text-amber-600" /></div><div className="flex flex-col justify-center flex-1 w-full"><div className="text-2xl mb-2">{data?.mistakeCategories.length ?? 0}</div><div className="text-sm text-muted-foreground leading-tight">Mistake Patterns</div></div></div></Card>
        <Card><div className="p-6 flex flex-col items-start justify-center min-h-[140px]"><div className="flex items-center justify-between w-full mb-4"><Target className="w-5 h-5 text-blue-600" /></div><div className="flex flex-col justify-center flex-1 w-full"><div className="text-2xl mb-2">{data?.topicClusters.filter((t) => t.needsWork).length ?? 0}</div><div className="text-sm text-muted-foreground leading-tight">Topics Need Focus</div></div></div></Card>
        <Card><div className="p-6 flex flex-col items-start justify-center min-h-[140px]"><div className="flex items-center justify-between w-full mb-4"><RotateCcw className="w-5 h-5 text-emerald-600" /></div><div className="flex flex-col justify-center flex-1 w-full"><div className="text-2xl mb-2">{data?.flaggedQuestions.filter((q) => q.score >= 70).length ?? 0}</div><div className="text-sm text-muted-foreground leading-tight">Ready to Retry</div></div></div></Card>
      </div>

      <Card className="mb-6">
        <CardHeader><CardTitle>Flagged Questions</CardTitle><CardDescription>Questions that need more practice</CardDescription></CardHeader>
        <CardContent>
          <div className="space-y-4">
            {(data?.flaggedQuestions || []).map((question) => (
              <Card key={question.id} hover>
                <div className="p-4">
                  <div className="flex items-start justify-between mb-3">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-2">
                        <h4>{question.title}</h4>
                        <Badge variant={question.difficulty === 'Easy' ? 'success' : question.difficulty === 'Medium' ? 'warning' : 'danger'}>{question.difficulty}</Badge>
                        <Badge variant="info">{question.topic}</Badge>
                      </div>
                      <div className="text-sm text-muted-foreground mb-2">Last attempt: {question.lastAttempt} · {question.attempts} attempts</div>
                      <div className="flex flex-wrap gap-2">
                        {question.issues.map((issue, index) => <span key={index} className="inline-flex items-center gap-1 px-2 py-1 bg-red-50 text-red-700 rounded text-xs"><AlertTriangle className="w-3 h-3" />{issue}</span>)}
                      </div>
                    </div>
                    <div className="text-right ml-4">
                      <div className={`text-2xl mb-2 ${getScoreColor(question.score)}`}>{question.score}%</div>
                      <Link to="/start"><Button variant="outline" size="sm"><RotateCcw className="w-4 h-4" />Retry</Button></Link>
                    </div>
                  </div>
                </div>
              </Card>
            ))}
          </div>
        </CardContent>
      </Card>

      <div className="grid grid-cols-2 gap-6 mb-6">
        <Card>
          <CardHeader><CardTitle>Common Mistake Patterns</CardTitle><CardDescription>Areas you frequently struggle with</CardDescription></CardHeader>
          <CardContent>
            <div className="space-y-3">
              {(data?.mistakeCategories || []).map((category) => (
                <div key={category.category} className="flex items-center justify-between p-3 bg-accent/50 rounded-lg">
                  <div className="flex-1">
                    <div className="flex items-center gap-2 mb-1"><span className="text-sm">{category.category}</span><Badge variant={getPriorityColor(category.priority)}>{category.priority} Priority</Badge></div>
                    <div className="text-xs text-muted-foreground">{category.count} instances</div>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Topics Requiring Focus</CardTitle><CardDescription>Organized by performance and frequency</CardDescription></CardHeader>
          <CardContent>
            <div className="space-y-3">
              {(data?.topicClusters || []).map((cluster) => (
                <div key={cluster.topic} className={`p-3 rounded-lg border-2 ${cluster.needsWork ? 'border-red-200 bg-red-50' : 'border-border bg-card'}`}>
                  <div className="flex items-center justify-between mb-2"><div className="flex items-center gap-2"><span className="text-sm">{cluster.topic}</span>{cluster.needsWork && <Badge variant="danger">Needs Work</Badge>}</div><span className={`text-sm ${getScoreColor(cluster.avgScore)}`}>{cluster.avgScore}% avg</span></div>
                  <div className="flex items-center justify-between"><div className="text-xs text-muted-foreground">{cluster.problemsToReview} problems to review</div><Link to="/start"><Button variant="ghost" size="sm">Practice</Button></Link></div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
