import { useState } from 'react';
import { useNavigate } from 'react-router';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '../components/Card';
import { Button } from '../components/Button';
import { Textarea } from '../components/Textarea';
import { Play } from 'lucide-react';
import { api } from '../lib/api';
import { useUser } from '../context/UserContext';

const topics = ['Arrays', 'Strings', 'Trees', 'Graphs', 'Dynamic Programming', 'Linked Lists', 'Hash Tables', 'Sorting & Searching'];
const difficulties = ['Easy', 'Medium', 'Hard'];
const styles = ['General SWE', 'FAANG Style', 'Intern Level', 'System Design Basics'];
const modes = ['Practice Mode', 'Realistic Mode'];
const durations = ['20 minutes', '30 minutes', '45 minutes', '60 minutes'];

export function StartInterview() {
  const navigate = useNavigate();
  const { defaultDuration, defaultDifficulty } = useUser();
  const [selectedTopic, setSelectedTopic] = useState('Arrays');
  const [selectedDifficulty, setSelectedDifficulty] = useState(defaultDifficulty || 'Medium');
  const [selectedStyle, setSelectedStyle] = useState('General SWE');
  const [selectedMode, setSelectedMode] = useState('Practice Mode');
  const [selectedDuration, setSelectedDuration] = useState(`${defaultDuration || 45} minutes`);
  const [notes, setNotes] = useState('');
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleStart = async () => {
    try {
      setStarting(true);
      setError(null);
      const durationMinutes = parseInt(selectedDuration.split(' ')[0], 10);
      const result = await api.startInterview({
        topic: selectedTopic,
        difficulty: selectedDifficulty,
        style: selectedStyle,
        mode: selectedMode,
        durationMinutes,
        notes,
        language: 'Python',
      });
      navigate(`/interview/${result.sessionId}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to start interview');
    } finally {
      setStarting(false);
    }
  };

  return (
    <div className="p-8 max-w-4xl mx-auto">
      <div className="mb-8">
        <h1 className="mb-2">Start New Interview</h1>
        <p className="text-muted-foreground">Configure your mock interview session</p>
        {error && <p className="text-sm text-red-600 mt-3">{error}</p>}
      </div>

      <div className="space-y-6">
        <Card>
          <CardHeader>
            <CardTitle>Select Topic</CardTitle>
            <CardDescription>Choose the area you want to practice</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-4 gap-3">
              {topics.map((topic) => (
                <button key={topic} onClick={() => setSelectedTopic(topic)} className={`p-3 rounded-lg border-2 transition-all cursor-pointer ${selectedTopic === topic ? 'border-primary bg-primary/5' : 'border-border hover:border-primary/50'}`}>
                  <div className="text-sm text-center">{topic}</div>
                </button>
              ))}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Difficulty Level</CardTitle><CardDescription>Choose the challenge level</CardDescription></CardHeader>
          <CardContent>
            <div className="grid grid-cols-3 gap-3">
              {difficulties.map((difficulty) => (
                <button key={difficulty} onClick={() => setSelectedDifficulty(difficulty)} className={`p-4 rounded-lg border-2 transition-all flex items-center justify-center min-h-[80px] cursor-pointer ${selectedDifficulty === difficulty ? 'border-primary bg-primary/5' : 'border-border hover:border-primary/50'}`}>
                  <div className={`inline-block px-3 py-1 rounded-md text-sm ${difficulty === 'Easy' ? 'bg-emerald-100 text-emerald-700' : difficulty === 'Medium' ? 'bg-amber-100 text-amber-700' : 'bg-red-100 text-red-700'}`}>{difficulty}</div>
                </button>
              ))}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Interview Style</CardTitle><CardDescription>Select the interview format</CardDescription></CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 gap-3">
              {styles.map((style) => (
                <button key={style} onClick={() => setSelectedStyle(style)} className={`p-4 rounded-lg border-2 transition-all text-left cursor-pointer ${selectedStyle === style ? 'border-primary bg-primary/5' : 'border-border hover:border-primary/50'}`}>
                  <div className="font-medium mb-1">{style}</div>
                  <div className="text-xs text-muted-foreground">
                    {style === 'General SWE' && 'Standard technical interview questions'}
                    {style === 'FAANG Style' && 'Advanced questions from top tech companies'}
                    {style === 'Intern Level' && 'Entry-level focused questions'}
                    {style === 'System Design Basics' && 'Fundamental system design concepts'}
                  </div>
                </button>
              ))}
            </div>
          </CardContent>
        </Card>

        <div className="grid grid-cols-2 gap-6">
          <Card>
            <CardHeader><CardTitle>Interview Mode</CardTitle></CardHeader>
            <CardContent><div className="space-y-2">{modes.map((mode) => <button key={mode} onClick={() => setSelectedMode(mode)} className={`w-full p-3 rounded-lg border-2 transition-all text-left cursor-pointer ${selectedMode === mode ? 'border-primary bg-primary/5' : 'border-border hover:border-primary/50'}`}><div className="text-sm">{mode}</div><div className="text-xs text-muted-foreground">{mode === 'Practice Mode' ? 'Hints and guidance available' : 'Simulates real interview pressure'}</div></button>)}</div></CardContent>
          </Card>

          <Card>
            <CardHeader><CardTitle>Duration</CardTitle></CardHeader>
            <CardContent><div className="space-y-2">{durations.map((duration) => <button key={duration} onClick={() => setSelectedDuration(duration)} className={`w-full p-3 rounded-lg border-2 transition-all cursor-pointer ${selectedDuration === duration ? 'border-primary bg-primary/5' : 'border-border hover:border-primary/50'}`}><div className="text-sm text-center">{duration}</div></button>)}</div></CardContent>
          </Card>
        </div>

        <Card>
          <CardHeader><CardTitle>Notes or Goals (Optional)</CardTitle><CardDescription>What do you want to focus on in this session?</CardDescription></CardHeader>
          <CardContent><Textarea placeholder="E.g., Focus on explaining my thought process clearly, practice edge case analysis..." rows={4} value={notes} onChange={(e) => setNotes(e.target.value)} /></CardContent>
        </Card>

        <Card className="bg-accent/50">
          <CardContent className="pt-6 pb-6 px-6">
            <div className="flex items-center justify-between gap-12">
              <div className="flex-1">
                <h3 className="mb-3">Session Configuration</h3>
                <div className="text-sm text-muted-foreground space-y-1">
                  <div><span className="font-medium">Topic:</span> {selectedTopic}</div>
                  <div><span className="font-medium">Difficulty:</span> {selectedDifficulty}</div>
                  <div><span className="font-medium">Style:</span> {selectedStyle}</div>
                  <div><span className="font-medium">Mode:</span> {selectedMode}</div>
                  <div><span className="font-medium">Duration:</span> {selectedDuration}</div>
                </div>
              </div>
              <div className="flex items-center">
                <Button size="lg" onClick={handleStart} disabled={starting}>
                  <Play className="w-5 h-5" />
                  {starting ? 'Starting...' : 'Start Interview'}
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
