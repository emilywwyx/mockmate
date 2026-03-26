import { useEffect, useState } from 'react';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '../components/Card';
import { Button } from '../components/Button';
import { Input } from '../components/Input';
import { useUser } from '../context/UserContext';

export function Settings() {
  const { userName, userEmail, defaultDuration, defaultDifficulty, hintsEnabled, saveSettings } = useUser();
  const [name, setName] = useState(userName);
  const [email, setEmail] = useState(userEmail);
  const [duration, setDuration] = useState(String(defaultDuration));
  const [difficulty, setDifficulty] = useState(defaultDifficulty);
  const [hints, setHints] = useState(hintsEnabled);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    setName(userName);
    setEmail(userEmail);
    setDuration(String(defaultDuration));
    setDifficulty(defaultDifficulty);
    setHints(hintsEnabled);
  }, [userName, userEmail, defaultDuration, defaultDifficulty, hintsEnabled]);

  const handleSave = async () => {
    await saveSettings({
      userName: name,
      userEmail: email,
      defaultDuration: parseInt(duration, 10),
      defaultDifficulty: difficulty,
      hintsEnabled: hints,
    });
    setSaved(true);
    setTimeout(() => setSaved(false), 1500);
  };

  return (
    <div className="p-8 max-w-4xl mx-auto">
      <div className="mb-8"><h1 className="mb-2">Settings</h1><p className="text-muted-foreground">Manage your account and preferences</p></div>
      <div className="space-y-6">
        <Card>
          <CardHeader><CardTitle>Profile Information</CardTitle><CardDescription>Update your personal details</CardDescription></CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div><label className="block text-sm mb-2">Full Name</label><Input placeholder="John Doe" value={name} onChange={(e) => setName(e.target.value)} /></div>
              <div><label className="block text-sm mb-2">Email</label><Input type="email" placeholder="user@email.com" value={email} onChange={(e) => setEmail(e.target.value)} /></div>
              <div><label className="block text-sm mb-2">Target Companies</label><Input placeholder="e.g., Google, Amazon, Microsoft" /></div>
              <Button onClick={handleSave}>{saved ? 'Saved!' : 'Save Changes'}</Button>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader><CardTitle>Interview Preferences</CardTitle><CardDescription>Customize your interview experience</CardDescription></CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="flex items-center justify-between py-3 border-b border-border"><div><div className="text-sm">Default Interview Duration</div><div className="text-xs text-muted-foreground">Set your preferred session length</div></div><select className="h-10 px-3 bg-input-background border border-border rounded-lg" value={duration} onChange={(e) => setDuration(e.target.value)}><option value="30">30 minutes</option><option value="45">45 minutes</option><option value="60">60 minutes</option></select></div>
              <div className="flex items-center justify-between py-3 border-b border-border"><div><div className="text-sm">Default Difficulty</div><div className="text-xs text-muted-foreground">Starting difficulty for new sessions</div></div><select className="h-10 px-3 bg-input-background border border-border rounded-lg" value={difficulty} onChange={(e) => setDifficulty(e.target.value)}><option>Easy</option><option>Medium</option><option>Hard</option></select></div>
              <div className="flex items-center justify-between py-3"><div><div className="text-sm">Enable Hints in Practice Mode</div><div className="text-xs text-muted-foreground">Allow AI to provide hints during practice</div></div><input type="checkbox" checked={hints} onChange={(e) => setHints(e.target.checked)} className="w-5 h-5" /></div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
