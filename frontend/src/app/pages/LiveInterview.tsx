import { useState, useEffect, useRef } from 'react';
import { useNavigate, useParams } from 'react-router';
import { Card } from '../components/Card';
import { Button } from '../components/Button';
import { Input } from '../components/Input';
import { Badge } from '../components/Badge';
import { Send, Lightbulb, StopCircle, Clock, Code } from 'lucide-react';
import Editor from 'react-simple-code-editor';
import { highlight, languages as prismLanguages } from 'prismjs';
import 'prismjs/components/prism-clike';
import 'prismjs/components/prism-javascript';
import 'prismjs/components/prism-python';
import 'prismjs/components/prism-java';
import { api } from '../lib/api';
import type { InterviewMessage, InterviewSession } from '../lib/types';

const stages = [
  'Problem Introduction',
  'Clarifying Questions',
  'Approach Discussion',
  'Coding Discussion',
  'Complexity Analysis',
  'Final Feedback'
];

const languages = ['Python', 'Java', 'JavaScript', 'Pseudocode'];
const languageMap: Record<string, any> = {
  'Python': prismLanguages.python,
  'Java': prismLanguages.java,
  'JavaScript': prismLanguages.javascript,
  'Pseudocode': prismLanguages.javascript,
};

const fallbackTemplates: Record<string, string> = {
  Python: 'def solve():\n    # Write your solution here\n    pass',
  Java: 'class Solution {\n    public void solve() {\n        // Write your solution here\n    }\n}',
  JavaScript: 'function solve() {\n  // Write your solution here\n}\n',
  Pseudocode: 'function solve():\n    # Outline your solution here\n',
};

export function LiveInterview() {
  const navigate = useNavigate();
  const { id = '1' } = useParams();
  const [currentStage, setCurrentStage] = useState(0);
  const [messages, setMessages] = useState<InterviewMessage[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [selectedLanguage, setSelectedLanguage] = useState('Python');
  const [codeDraft, setCodeDraft] = useState(fallbackTemplates['Python']);
  const [session, setSession] = useState<InterviewSession | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const [rightPanelWidth, setRightPanelWidth] = useState(384);
  const [isResizing, setIsResizing] = useState(false);
  const leftPanelRef = useRef<HTMLDivElement>(null);
  const [leftPanelWidth, setLeftPanelWidth] = useState(0);
  const [timeRemaining, setTimeRemaining] = useState(0);

  useEffect(() => {
    const updateLeftPanelWidth = () => {
      if (leftPanelRef.current) setLeftPanelWidth(leftPanelRef.current.offsetWidth);
    };
    updateLeftPanelWidth();
    window.addEventListener('resize', updateLeftPanelWidth);
    return () => window.removeEventListener('resize', updateLeftPanelWidth);
  }, [rightPanelWidth]);

  const isNarrow = leftPanelWidth < 600;
  const isVeryNarrow = leftPanelWidth < 450;

  useEffect(() => {
    api.getInterview(id)
      .then((data) => {
        setSession(data);
        setMessages(data.messages);
        setCurrentStage(data.stageIndex);
        setSelectedLanguage(data.language || 'Python');
        setCodeDraft(data.codeDraft || data.problem.starter_templates?.[data.language] || fallbackTemplates[data.language] || fallbackTemplates['Python']);
        setTimeRemaining(data.remainingSeconds || data.durationMinutes * 60);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [id]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  useEffect(() => {
    if (!session) return;
    const interval = setInterval(() => {
      setTimeRemaining((prev) => Math.max(0, prev - 1));
    }, 1000);
    return () => clearInterval(interval);
  }, [session?.id]);

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  };

  const refreshFromResponse = (data: { messages: InterviewMessage[]; stageIndex: number; remainingSeconds: number }) => {
    setMessages(data.messages);
    setCurrentStage(data.stageIndex);
    setTimeRemaining(data.remainingSeconds);
  };

  const handleSend = async () => {
    if (!session || (!inputValue.trim() && !codeDraft.trim())) return;
    try {
      const response = await api.sendMessage(String(session.id), inputValue, codeDraft, selectedLanguage);
      setInputValue('');
      refreshFromResponse(response);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to send message');
    }
  };

  const handleHint = async () => {
    if (!session) return;
    try {
      const response = await api.askHint(String(session.id));
      refreshFromResponse(response);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch hint');
    }
  };

  const handleEnd = async () => {
    if (!session) return;
    try {
      await api.finishInterview(String(session.id));
      navigate(`/feedback/${session.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to finish interview');
    }
  };

  const handleMouseDown = () => setIsResizing(true);

  useEffect(() => {
    const handleMouseMove = (e: MouseEvent) => {
      if (!isResizing) return;
      const newWidth = window.innerWidth - e.clientX;
      if (newWidth >= 300 && newWidth <= 800) setRightPanelWidth(newWidth);
    };
    const handleMouseUp = () => setIsResizing(false);
    if (isResizing) {
      document.addEventListener('mousemove', handleMouseMove);
      document.addEventListener('mouseup', handleMouseUp);
    }
    return () => {
      document.removeEventListener('mousemove', handleMouseMove);
      document.removeEventListener('mouseup', handleMouseUp);
    };
  }, [isResizing]);

  if (loading) return <div className="p-8">Loading interview session...</div>;
  if (error && !session) return <div className="p-8 text-red-600">Failed to load interview: {error}</div>;
  if (!session) return null;

  const currentProblem = session.problem;
  const currentTemplate = currentProblem.starter_templates?.[selectedLanguage] || fallbackTemplates[selectedLanguage];

  return (
    <div className="flex h-screen overflow-hidden">
      <div ref={leftPanelRef} className="flex-1 flex flex-col">
        <div className={`border-b border-border bg-card ${isVeryNarrow ? 'px-3 py-3' : isNarrow ? 'px-4 py-3' : 'px-6 py-4'}`}>
          <div className={`flex items-center justify-between ${isNarrow ? 'gap-3' : 'gap-4'}`}>
            <div className={isNarrow ? 'min-w-0' : ''}>
              <h2 className={`mb-1 ${isVeryNarrow ? 'text-base' : ''}`}>Mock Interview Session</h2>
              <div className={`flex items-center gap-2 text-sm text-muted-foreground ${isNarrow ? 'flex-wrap' : ''}`}>
                <Badge variant="info">{session.topic}</Badge>
                <Badge variant={session.difficulty === 'Easy' ? 'success' : session.difficulty === 'Medium' ? 'warning' : 'danger'}>{session.difficulty}</Badge>
                {!isVeryNarrow && <><span>•</span><span>{session.mode}</span></>}
              </div>
            </div>
            <div className={`flex items-center ${isNarrow ? 'gap-2 flex-col items-end' : 'gap-3'}`}>
              <div className="flex items-center gap-2 text-sm whitespace-nowrap">
                <Clock className="w-4 h-4 text-muted-foreground" />
                <span>{formatTime(timeRemaining)}</span>
              </div>
              <Button variant="destructive" onClick={handleEnd} className={isVeryNarrow ? 'text-sm px-3' : ''}>
                <StopCircle className="w-4 h-4" />
                {!isVeryNarrow && 'End Interview'}
              </Button>
            </div>
          </div>
          {error && <div className="text-xs text-red-600 mt-2">{error}</div>}
        </div>

        <div className={`flex-1 overflow-auto space-y-4 ${isVeryNarrow ? 'p-3' : isNarrow ? 'p-4' : 'p-6'}`}>
          {messages.map((message) => (
            <div key={message.id} className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`${isNarrow ? 'max-w-full' : 'max-w-2xl'} rounded-lg ${isVeryNarrow ? 'p-3' : 'p-4'} ${message.role === 'user' ? 'bg-primary text-primary-foreground' : 'bg-card border border-border'}`}>
                <div className="text-sm mb-1 whitespace-pre-wrap">{message.content}</div>
                <div className={`text-xs ${message.role === 'user' ? 'text-primary-foreground/70' : 'text-muted-foreground'}`}>{message.timestamp}</div>
              </div>
            </div>
          ))}
          <div ref={messagesEndRef} />
        </div>

        <div className={`border-t border-border bg-card ${isVeryNarrow ? 'p-2' : 'p-4'}`}>
          <div className={`flex ${isVeryNarrow ? 'gap-1' : 'gap-2'}`}>
            <Input placeholder={isVeryNarrow ? 'Type here...' : 'Type your response or ask a question...'} value={inputValue} onChange={(e) => setInputValue(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && handleSend()} className="flex-1" />
            {!isVeryNarrow && <Button variant="outline" onClick={handleHint}><Lightbulb className="w-4 h-4" />Hint</Button>}
            <Button onClick={handleSend} className={isVeryNarrow ? 'px-3' : ''}><Send className="w-4 h-4" />{!isVeryNarrow && 'Send'}</Button>
          </div>
        </div>
      </div>

      <div onMouseDown={handleMouseDown} className={`w-1 bg-border hover:bg-primary cursor-col-resize transition-colors ${isResizing ? 'bg-primary' : ''}`} style={{ userSelect: 'none' }} />

      <div className="border-l border-border bg-card overflow-auto" style={{ width: rightPanelWidth }}>
        <div className="p-6">
          <h3 className="mb-4">Current Problem</h3>
          <Card className="mb-6">
            <div className="p-4">
              <h4 className="mb-2">{currentProblem.title}</h4>
              <div className="flex gap-2 mb-4">
                <Badge variant={currentProblem.difficulty === 'Easy' ? 'success' : currentProblem.difficulty === 'Medium' ? 'warning' : 'danger'}>{currentProblem.difficulty}</Badge>
                <Badge variant="info">{currentProblem.topic}</Badge>
              </div>
              <div className="text-sm text-muted-foreground space-y-3">
                <p>{currentProblem.description}</p>
                {(currentProblem.constraints || []).map((constraint) => <p key={constraint}>{constraint}</p>)}
                {currentProblem.examples.map((example, index) => (
                  <div key={index} className="mt-4">
                    <div className="text-sm mb-2">Example {index + 1}:</div>
                    <div className="bg-secondary p-3 rounded-lg text-xs font-mono">
                      <div>Input: {example.input}</div>
                      <div>Output: {example.output}</div>
                      {example.explanation && <div>Explanation: {example.explanation}</div>}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </Card>

          <div className="mb-6">
            <h4 className="mb-3">Code Draft</h4>
            <Card>
              <div className="p-4">
                <div className="flex items-center gap-2 mb-3">
                  <Code className="w-4 h-4 text-muted-foreground" />
                  <select value={selectedLanguage} onChange={(e) => { setSelectedLanguage(e.target.value); setCodeDraft(currentProblem.starter_templates?.[e.target.value] || fallbackTemplates[e.target.value]); }} className="flex-1 px-3 py-2 bg-input-background border border-border rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-ring/20">
                    {languages.map((lang) => <option key={lang} value={lang}>{lang}</option>)}
                  </select>
                </div>
                <div className="code-editor-wrapper border border-border rounded-lg bg-secondary overflow-hidden" onWheel={(e) => { const element = e.currentTarget; const atTop = element.scrollTop === 0; const atBottom = element.scrollTop + element.clientHeight >= element.scrollHeight; if ((e.deltaY < 0 && !atTop) || (e.deltaY > 0 && !atBottom)) e.stopPropagation(); }}>
                  <div className="code-editor-container max-h-[384px] overflow-auto">
                    <Editor value={codeDraft || currentTemplate} onValueChange={setCodeDraft} highlight={(code) => highlight(code, languageMap[selectedLanguage] || prismLanguages.javascript)} padding={12} style={{ minHeight: '384px', fontFamily: 'inherit', fontSize: 'inherit', lineHeight: 'inherit' }} />
                  </div>
                </div>
              </div>
            </Card>
          </div>

          <div className="mb-6">
            <h4 className="mb-3">Interview Progress</h4>
            <div className="space-y-2">
              {stages.map((stage, index) => (
                <div key={stage} className={`flex items-center gap-3 p-2 rounded-lg ${index === currentStage ? 'bg-primary/10 text-primary' : index < currentStage ? 'text-muted-foreground' : 'text-muted-foreground/50'}`}>
                  <div className={`w-6 h-6 rounded-full flex items-center justify-center text-xs ${index < currentStage ? 'bg-primary text-primary-foreground' : index === currentStage ? 'bg-primary/20 text-primary' : 'bg-secondary'}`}>{index < currentStage ? '✓' : index + 1}</div>
                  <span className="text-sm">{stage}</span>
                </div>
              ))}
            </div>
          </div>

          <Card>
            <div className="p-4">
              <h4 className="mb-2">Tips</h4>
              <ul className="text-sm text-muted-foreground space-y-2 list-disc list-inside">
                <li>Ask clarifying questions before coding</li>
                <li>Explain your approach clearly</li>
                <li>Discuss time and space complexity</li>
                <li>Consider edge cases</li>
              </ul>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
