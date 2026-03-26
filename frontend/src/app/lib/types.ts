export type Difficulty = 'Easy' | 'Medium' | 'Hard';
export type SettingsResponse = {
  userName: string;
  userEmail: string;
  defaultDuration: number;
  defaultDifficulty: string;
  hintsEnabled: boolean;
};

export type DashboardRecentSession = {
  id: number;
  topic: string;
  difficulty: Difficulty;
  score: number;
  date: string;
};

export type TopicProgress = {
  topic: string;
  sessions: number;
  avgScore: number;
};

export type DashboardResponse = {
  totalSessions: number;
  questionsPracticed: number;
  topicsCovered: number;
  weakestTopic: string;
  recentSessions: DashboardRecentSession[];
  topicProgress: TopicProgress[];
  recommendedNextSteps: string[];
};

export type HistorySession = {
  id: number;
  topic: string;
  difficulty: Difficulty;
  score: number;
  date: string;
  relativeDate: string;
  status: string;
  duration: string;
};

export type HistoryResponse = {
  sessions: HistorySession[];
  averageScore: number;
  averageDuration: number;
  topicsCovered: number;
};

export type ReviewFlaggedQuestion = {
  id: number;
  title: string;
  topic: string;
  difficulty: Difficulty;
  lastAttempt: string;
  score: number;
  attempts: number;
  issues: string[];
};

export type ReviewResponse = {
  flaggedQuestions: ReviewFlaggedQuestion[];
  mistakeCategories: { category: string; count: number; priority: string }[];
  topicClusters: { topic: string; problemsToReview: number; avgScore: number; needsWork: boolean }[];
};

export type ProblemExample = { input: string; output: string; explanation?: string };
export type Problem = {
  id: string;
  title: string;
  topic: string;
  difficulty: Difficulty;
  description: string;
  constraints?: string[];
  examples: ProblemExample[];
  starter_templates: Record<string, string>;
};

export type InterviewMessage = {
  id: number;
  role: 'ai' | 'user';
  content: string;
  timestamp: string;
};

export type InterviewSession = {
  id: number;
  topic: string;
  difficulty: Difficulty;
  mode: string;
  style: string;
  durationMinutes: number;
  duration: string;
  remainingSeconds: number;
  language: string;
  codeDraft: string;
  stage: string;
  stageIndex: number;
  messages: InterviewMessage[];
  problem: Problem;
};

export type InterviewStartPayload = {
  topic: string;
  difficulty: string;
  style: string;
  mode: string;
  durationMinutes: number;
  notes: string;
  language: string;
};

export type InterviewStartResponse = { sessionId: number };

export type SendMessageResponse = {
  messages: InterviewMessage[];
  stage: string;
  stageIndex: number;
  problem: Problem;
  remainingSeconds: number;
};

export type Feedback = {
  sessionId: number;
  overallScore: number;
  communicationScore: number;
  problemSolvingScore: number;
  technicalScore: number;
  topic: string;
  difficulty: string;
  duration: string;
  durationUsed: string;
  date: string;
  strengths: string[];
  improvements: string[];
  missedEdgeCases: string[];
  suggestedTopics: string[];
  communicationFeedback: string;
  problemSolvingFeedback: string;
};
