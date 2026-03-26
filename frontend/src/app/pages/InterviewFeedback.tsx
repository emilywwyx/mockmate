import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '../components/Card';
import { Button } from '../components/Button';
import { Badge } from '../components/Badge';
import { Play, BookOpen, CheckCircle2, AlertCircle, TrendingUp, MessageSquare, Lightbulb } from 'lucide-react';
import { api } from '../lib/api';
import type { Feedback } from '../lib/types';

export function InterviewFeedback() {
  const { id = '1' } = useParams();
  const navigate = useNavigate();
  const [feedbackData, setFeedbackData] = useState<Feedback | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getFeedback(id).then(setFeedbackData).catch((err) => setError(err.message));
  }, [id]);

  const handleStartAnother = () => navigate('/start');
  const handleAddToReview = async () => {
    await api.markReview(id);
    navigate('/review');
  };

  if (!feedbackData && !error) return <div className="p-8 max-w-6xl mx-auto">Loading feedback...</div>;
  if (error) return <div className="p-8 max-w-6xl mx-auto text-red-600">Failed to load feedback: {error}</div>;
  if (!feedbackData) return null;

  return (
    <div className="p-8 max-w-6xl mx-auto">
      <div className="mb-8">
        <h1 className="mb-2">Interview Feedback</h1>
        <p className="text-muted-foreground">Session completed on {feedbackData.date}</p>
      </div>

      <Card className="mb-6 bg-blue-50/50">
        <div className="p-8">
          <div className="grid grid-cols-2 gap-8">
            <div>
              <div className="text-sm text-muted-foreground mb-2">Overall Performance</div>
              <div className="text-6xl text-emerald-600 mb-4">{feedbackData.overallScore}%</div>
              <div className="flex items-center gap-2 text-sm">
                <Badge variant="info">{feedbackData.topic}</Badge>
                <Badge variant={feedbackData.difficulty === 'Easy' ? 'success' : feedbackData.difficulty === 'Medium' ? 'warning' : 'danger'}>{feedbackData.difficulty}</Badge>
                <span className="text-muted-foreground">• {feedbackData.durationUsed}</span>
              </div>
            </div>
            <div className="space-y-4">
              <div className="flex justify-between items-center"><span className="text-sm text-muted-foreground">Communication</span><span className="text-2xl text-emerald-600">{feedbackData.communicationScore}%</span></div>
              <div className="flex justify-between items-center"><span className="text-sm text-muted-foreground">Problem Solving</span><span className="text-2xl text-emerald-600">{feedbackData.problemSolvingScore}%</span></div>
              <div className="flex justify-between items-center"><span className="text-sm text-muted-foreground">Technical</span><span className="text-2xl text-emerald-600">{feedbackData.technicalScore}%</span></div>
            </div>
          </div>
        </div>
      </Card>

      <div className="grid grid-cols-2 gap-6 mb-6">
        <Card>
          <CardHeader><div className="flex items-center gap-2"><CheckCircle2 className="w-5 h-5 text-emerald-600" /><CardTitle>Strengths</CardTitle></div><CardDescription>What you did well</CardDescription></CardHeader>
          <CardContent><ul className="space-y-3">{feedbackData.strengths.map((strength, index) => <li key={index} className="flex items-start gap-3"><CheckCircle2 className="w-4 h-4 text-emerald-600 mt-0.5 flex-shrink-0" /><span className="text-sm">{strength}</span></li>)}</ul></CardContent>
        </Card>
        <Card>
          <CardHeader><div className="flex items-center gap-2"><TrendingUp className="w-5 h-5 text-amber-600" /><CardTitle>Areas to Improve</CardTitle></div><CardDescription>Focus areas for next time</CardDescription></CardHeader>
          <CardContent><ul className="space-y-3">{feedbackData.improvements.map((improvement, index) => <li key={index} className="flex items-start gap-3"><AlertCircle className="w-4 h-4 text-amber-600 mt-0.5 flex-shrink-0" /><span className="text-sm">{improvement}</span></li>)}</ul></CardContent>
        </Card>
      </div>

      <div className="grid grid-cols-2 gap-6 mb-6">
        <Card>
          <CardHeader><div className="flex items-center gap-2"><AlertCircle className="w-5 h-5 text-red-600" /><CardTitle>Missed Edge Cases</CardTitle></div><CardDescription>Important scenarios to consider</CardDescription></CardHeader>
          <CardContent><ul className="space-y-3">{feedbackData.missedEdgeCases.map((edgeCase, index) => <li key={index} className="flex items-start gap-3"><AlertCircle className="w-4 h-4 text-red-600 mt-0.5 flex-shrink-0" /><span className="text-sm">{edgeCase}</span></li>)}</ul></CardContent>
        </Card>
        <Card>
          <CardHeader><div className="flex items-center gap-2"><Lightbulb className="w-5 h-5 text-blue-600" /><CardTitle>Suggested Next Topics</CardTitle></div><CardDescription>Build on what you learned</CardDescription></CardHeader>
          <CardContent><div className="space-y-3">{feedbackData.suggestedTopics.map((topic, index) => <div key={index} className="flex items-center justify-between p-3 bg-accent/50 rounded-lg"><span className="text-sm">{topic}</span><Button variant="ghost" size="sm">Practice</Button></div>)}</div></CardContent>
        </Card>
      </div>

      <Card className="mb-6"><CardHeader><div className="flex items-center gap-2"><MessageSquare className="w-5 h-5 text-blue-600" /><CardTitle>Communication Feedback</CardTitle></div></CardHeader><CardContent><p className="text-sm text-muted-foreground leading-relaxed">{feedbackData.communicationFeedback}</p></CardContent></Card>
      <Card className="mb-8"><CardHeader><div className="flex items-center gap-2"><BookOpen className="w-5 h-5 text-purple-600" /><CardTitle>Problem-Solving Feedback</CardTitle></div></CardHeader><CardContent><p className="text-sm text-muted-foreground leading-relaxed">{feedbackData.problemSolvingFeedback}</p></CardContent></Card>

      <div className="flex gap-4 justify-center"><Button size="lg" onClick={handleStartAnother}><Play className="w-5 h-5" />Start Another Interview</Button><Button variant="outline" size="lg" onClick={handleAddToReview}><BookOpen className="w-5 h-5" />Add to Review List</Button></div>
    </div>
  );
}
