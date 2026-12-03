from __future__ import annotations

import json
import os
import random
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

from sample_data import DEFAULT_PROBLEM, PROBLEMS_BY_KEY

STAGES = [
    'problem_introduction',
    'clarifying_questions',
    'approach_discussion',
    'coding_discussion',
    'complexity_analysis',
    'final_feedback',
]
NEXT_STAGE = {
    'problem_introduction': 'clarifying_questions',
    'clarifying_questions': 'approach_discussion',
    'approach_discussion': 'coding_discussion',
    'coding_discussion': 'complexity_analysis',
    'complexity_analysis': 'final_feedback',
    'final_feedback': 'final_feedback',
}

ACK_WORDS = {'ok', 'okay', 'thanks', 'thank you', 'got it', 'sure', 'sounds good', 'cool', 'understood'}
LOW_CONFIDENCE = {'i do not know', "i don't know", 'not sure', 'no idea', 'idk'}
CLARIFY_WORDS = {'constraint', 'constraints', 'duplicate', 'duplicates', 'negative', 'empty', 'sorted', 'null', 'length 0', '0 length', 'zero length', 'diagonal', 'one solution'}
APPROACH_WORDS = {'hash', 'map', 'dictionary', 'prefix', 'sum', 'window', 'pointer', 'two pointer', 'sort', 'dfs', 'bfs', 'queue', 'stack', 'dp', 'dynamic programming', 'memo'}
COMPLEXITY_WORDS = {'complexity', 'big o', 'time', 'space', 'o('}
CODE_WORDS = {'for ', 'while ', 'return', 'if ', 'def ', 'class ', 'public ', 'function ', '=>', 'vector', 'List', 'HashMap'}


def _safe_json_loads(raw: str) -> dict[str, Any] | None:
    raw = raw.strip()
    if not raw:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r'\{.*\}', raw, re.DOTALL)
        if not match:
            return None
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            return None


def _session_date(session: dict[str, Any]) -> str:
    started = session.get('startedAt') or session.get('started_at') or ''
    return str(started).replace('T', ' ').split(' ')[0]


def normalize_text(text: str) -> str:
    return ' '.join((text or '').lower().strip().split())


def contains_any(text: str, phrases: set[str]) -> bool:
    return any(p in text for p in phrases)


@dataclass
class LLMClient:
    api_key: str | None = None
    model: str | None = None
    base_url: str | None = None

    def __post_init__(self) -> None:
        self.model = self.model or os.getenv('OPENAI_MODEL', 'gpt-4o-mini')
        self.base_url = self.base_url or os.getenv('OPENAI_BASE_URL', 'https://api.openai.com/v1')

    @property
    def mock_mode(self) -> bool:
        return not bool(self.api_key)

    def choose_problem(self, topic: str, difficulty: str) -> dict[str, Any]:
        options = PROBLEMS_BY_KEY.get((topic, difficulty))
        if options:
            return random.choice(options)
        for (t, _d), items in PROBLEMS_BY_KEY.items():
            if t == topic:
                return random.choice(items)
        return DEFAULT_PROBLEM

    def opening_messages(self, problem: dict[str, Any], mode: str) -> list[str]:
        return [
            f"Hello! I am your AI interviewer for this session. We will go step by step, and you can ask clarifying questions before coding.",
            f"Today's problem is {problem['title']}. {problem['description']}",
            f"We are in {mode}. Start by listing the assumptions you want to confirm and the main edge cases you care about.",
        ]

    def next_reply(self, stage: str, user_message: str, code: str = '', language: str = 'Python', session: dict[str, Any] | None = None, transcript: list[dict[str, Any]] | None = None, problem: dict[str, Any] | None = None) -> tuple[str, str]:
        if self.mock_mode:
            return self._mock_next_reply(stage, user_message, code, language=language, session=session, transcript=transcript or [], problem=problem)
        try:
            return self._openai_next_reply(stage, user_message, code, language=language, session=session, transcript=transcript or [], problem=problem)
        except Exception:
            return self._mock_next_reply(stage, user_message, code, language=language, session=session, transcript=transcript or [], problem=problem)

    def hint(self, stage: str, topic: str, problem: dict[str, Any] | None = None, transcript: list[dict[str, Any]] | None = None, code: str = '') -> str:
        if self.mock_mode:
            return self._mock_hint(stage, topic, problem, code)
        try:
            return self._openai_hint(stage, topic, problem=problem, transcript=transcript or [], code=code)
        except Exception:
            return self._mock_hint(stage, topic, problem, code)

    def generate_feedback(self, session: dict[str, Any], transcript: list[dict[str, Any]], code: str = '') -> dict[str, Any]:
        if self.mock_mode:
            return self._mock_feedback(session, transcript, code)
        try:
            return self._openai_feedback(session, transcript, code)
        except Exception:
            return self._mock_feedback(session, transcript, code)

    def _openai_chat(self, messages: list[dict[str, str]], temperature: float = 0.3) -> str:
        payload = json.dumps({'model': self.model, 'messages': messages, 'temperature': temperature}).encode('utf-8')
        req = urllib.request.Request(
            f"{self.base_url.rstrip('/')}/chat/completions",
            data=payload,
            headers={'Authorization': f'Bearer {self.api_key}', 'Content-Type': 'application/json'},
            method='POST',
        )
        try:
            with urllib.request.urlopen(req, timeout=45) as response:
                data = json.loads(response.read().decode('utf-8'))
                return data['choices'][0]['message']['content']
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode('utf-8', errors='ignore')
            raise RuntimeError(f'LLM request failed: {detail}') from exc

    def _openai_next_reply(self, stage: str, user_message: str, code: str, language: str, session: dict[str, Any] | None, transcript: list[dict[str, Any]], problem: dict[str, Any] | None) -> tuple[str, str]:
        prompt = {
            'stage': stage,
            'session': session,
            'problem': problem,
            'recent_transcript': transcript[-10:],
            'latest_user_message': user_message,
            'latest_code_draft': code[-2000:],
            'language': language,
            'instruction': 'Respond naturally as a coding interviewer. Use the candidate message and code. If the message is just thanks/ok, react appropriately instead of ignoring context. Return strict JSON with keys reply and next_stage.'
        }
        raw = self._openai_chat([
            {'role': 'system', 'content': 'You are a sharp but supportive software engineering interviewer. Use the candidate input, not generic filler. Valid stages: problem_introduction, clarifying_questions, approach_discussion, coding_discussion, complexity_analysis, final_feedback. Return strict JSON only.'},
            {'role': 'user', 'content': json.dumps(prompt)}
        ])
        parsed = _safe_json_loads(raw)
        if not parsed or 'reply' not in parsed:
            raise RuntimeError('Invalid LLM response')
        next_stage = parsed.get('next_stage') or NEXT_STAGE.get(stage, 'final_feedback')
        if next_stage not in NEXT_STAGE:
            next_stage = NEXT_STAGE.get(stage, 'final_feedback')
        return str(parsed['reply']).strip(), str(next_stage)

    def _openai_hint(self, stage: str, topic: str, problem: dict[str, Any] | None, transcript: list[dict[str, Any]], code: str) -> str:
        raw = self._openai_chat([
            {'role': 'system', 'content': 'You are an interviewer giving a concise non-spoiler hint. 1 to 3 sentences only.'},
            {'role': 'user', 'content': json.dumps({'stage': stage, 'topic': topic, 'problem': problem, 'recent_transcript': transcript[-6:], 'latest_code_draft': code[-1200:]})}
        ], temperature=0.2)
        return raw.strip()

    def _openai_feedback(self, session: dict[str, Any], transcript: list[dict[str, Any]], code: str) -> dict[str, Any]:
        raw = self._openai_chat([
            {'role': 'system', 'content': 'You are a fair mock interview evaluator. Return strict JSON only with keys overallScore, communicationScore, problemSolvingScore, technicalScore, strengths, improvements, missedEdgeCases, suggestedTopics, communicationFeedback, problemSolvingFeedback.'},
            {'role': 'user', 'content': json.dumps({'session': session, 'transcript': transcript, 'code': code[-1800:]})}
        ], temperature=0.2)
        parsed = _safe_json_loads(raw)
        if not parsed:
            raise RuntimeError('Invalid feedback JSON')
        return {
            'sessionId': session['id'],
            'overallScore': int(parsed.get('overallScore', 80)),
            'communicationScore': int(parsed.get('communicationScore', 82)),
            'problemSolvingScore': int(parsed.get('problemSolvingScore', 80)),
            'technicalScore': int(parsed.get('technicalScore', 78)),
            'topic': session['topic'],
            'difficulty': session['difficulty'],
            'duration': session.get('duration'),
            'durationUsed': session.get('durationUsed') or session.get('duration'),
            'date': _session_date(session),
            'strengths': list(parsed.get('strengths', ['Asked useful clarification questions', 'Structured the approach clearly'])),
            'improvements': list(parsed.get('improvements', ['Give more detail on complexity tradeoffs'])),
            'missedEdgeCases': list(parsed.get('missedEdgeCases', ['Empty input', 'Single element edge cases'])),
            'suggestedTopics': list(parsed.get('suggestedTopics', ['Hash Tables', 'Two Pointers', 'Sliding Window'])),
            'communicationFeedback': str(parsed.get('communicationFeedback', 'Your communication was organized and understandable.')),
            'problemSolvingFeedback': str(parsed.get('problemSolvingFeedback', 'Your approach was promising. Tighten correctness arguments and edge-case coverage.')),
        }

    def _clarification_answer(self, text: str, problem: dict[str, Any]) -> str:
        clarifications = problem.get('clarifications', {})
        for key, answer in clarifications.items():
            if key in text:
                return answer
        if '?' in text:
            return 'Reasonable question. State the assumption you want to make, then continue with your approach if you are satisfied with it.'
        return 'Those assumptions are reasonable. Continue by naming the algorithm or data structure you want to use.'

    def _stage_from_signal(self, stage: str, text: str, code: str) -> str:
        normalized = normalize_text(text)
        if contains_any(normalized, LOW_CONFIDENCE):
            return stage
        if stage in {'problem_introduction', 'clarifying_questions'}:
            if contains_any(normalized, CLARIFY_WORDS) or '?' in text:
                return 'approach_discussion'
            if contains_any(normalized, APPROACH_WORDS):
                return 'approach_discussion'
            return 'clarifying_questions'
        if stage == 'approach_discussion':
            if code.strip() or contains_any(normalized, CODE_WORDS):
                return 'coding_discussion'
            if contains_any(normalized, COMPLEXITY_WORDS):
                return 'complexity_analysis'
            return 'approach_discussion'
        if stage == 'coding_discussion':
            if contains_any(normalized, COMPLEXITY_WORDS):
                return 'complexity_analysis'
            return 'coding_discussion'
        if stage == 'complexity_analysis':
            return 'final_feedback'
        return 'final_feedback'

    def _mock_next_reply(self, stage: str, user_message: str, code: str, language: str = 'Python', session: dict[str, Any] | None = None, transcript: list[dict[str, Any]] | None = None, problem: dict[str, Any] | None = None) -> tuple[str, str]:
        problem = problem or (session or {}).get('problem') or DEFAULT_PROBLEM
        text = normalize_text(user_message)
        transcript = transcript or []
        latest_ai = next((m.get('content', '') for m in reversed(transcript) if m.get('role') == 'ai'), '')
        has_code = bool(code.strip())

        if text in ACK_WORDS:
            if stage in {'problem_introduction', 'clarifying_questions'}:
                return ('Great. What assumptions would you confirm before coding, and what edge cases would you call out?', 'clarifying_questions')
            if stage == 'approach_discussion':
                return ('Nice. Now name the main data structure or invariant your approach relies on.', 'approach_discussion')
            if stage == 'coding_discussion':
                return ('Okay. Keep going and explain the key lines of your implementation as you write them.', 'coding_discussion')
            if stage == 'complexity_analysis':
                return ('Good. Close by stating the final time and space complexity.', 'complexity_analysis')

        if contains_any(text, LOW_CONFIDENCE):
            if stage in {'problem_introduction', 'clarifying_questions'}:
                return ('That is okay. Start simple: tell me one assumption you want to confirm, such as whether negatives, duplicates, or empty input matter here.', 'clarifying_questions')
            if stage == 'approach_discussion':
                return (f"No problem. A good starting point is to think about {problem['hints'][0].lower()} What state might you want to track?", 'approach_discussion')
            if stage == 'coding_discussion':
                return (f"Try sketching just the function body in {language}. Start with initialization, then one loop, then the return statement.", 'coding_discussion')

        if stage in {'problem_introduction', 'clarifying_questions'}:
            if contains_any(text, CLARIFY_WORDS) or '?' in user_message:
                answer = self._clarification_answer(text, problem)
                return (f"{answer} With that clarified, walk me through your high-level approach and the main data structure you would use.", 'approach_discussion')
            if contains_any(text, APPROACH_WORDS):
                return ('Good direction. Be more explicit: what invariant or lookup structure are you maintaining, and why does that lead to the correct answer?', 'approach_discussion')
            return ('Before coding, what clarifying questions or assumptions would you want to confirm?', 'clarifying_questions')

        if stage == 'approach_discussion':
            if contains_any(text, APPROACH_WORDS):
                if 'prefix' in text and 'sum' in text:
                    return ('Prefix sums make sense here. What exactly would you store in the hash map, and why do you want the earliest index for a given prefix sum?', 'approach_discussion' if not has_code else 'coding_discussion')
                if 'hash' in text or 'map' in text or 'dictionary' in text:
                    return ('A hash map sounds promising. What key and value are you storing, and how does that let you find the answer in constant average time?', 'approach_discussion' if not has_code else 'coding_discussion')
                if 'window' in text:
                    return ('Sliding window can work only under certain conditions. Does this problem have any negatives that would break that approach?', 'approach_discussion')
                if 'dfs' in text or 'bfs' in text or 'queue' in text or 'stack' in text:
                    return ('That traversal idea is reasonable. What state do you need to mark or track to avoid revisiting work?', 'approach_discussion' if not has_code else 'coding_discussion')
                return ('Good start. Now talk me through correctness: why does this approach always find the right answer?', 'approach_discussion')
            if has_code:
                return ('I see you started coding. Walk me through the main logic in your draft and tell me which edge cases you are handling.', 'coding_discussion')
            return ('Let’s move to the approach. What algorithm would you use and why?', 'approach_discussion')

        if stage == 'coding_discussion':
            if has_code:
                if contains_any(text, COMPLEXITY_WORDS):
                    return ('Nice. Give me the final time and space complexity, and mention one tradeoff compared with the most obvious alternative.', 'complexity_analysis')
                if any(token in code for token in ['for', 'while', 'return', 'if', 'def ', 'class ', 'public ']):
                    return ('Your draft is moving in the right direction. What are the trickiest edge cases here, and what output should your code produce for them?', 'coding_discussion')
                return ('You have the skeleton. Keep filling in the main loop or lookup logic and explain the invariant as you go.', 'coding_discussion')
            return (f"Use the Code Draft box to sketch your {language} solution. Start with the main loop or helper structure, then explain what each part is doing.", 'coding_discussion')

        if stage == 'complexity_analysis':
            if contains_any(text, COMPLEXITY_WORDS):
                return ('Good. I have enough signal now. I will generate your feedback based on your clarifications, approach, and code draft.', 'final_feedback')
            return ('Before we wrap up, explicitly state the time complexity and space complexity.', 'complexity_analysis')

        return ('Thanks. I have enough information to generate feedback now.', 'final_feedback')

    def _mock_hint(self, stage: str, topic: str, problem: dict[str, Any] | None = None, code: str = '') -> str:
        problem = problem or DEFAULT_PROBLEM
        if stage in {'problem_introduction', 'clarifying_questions'}:
            return 'Start by checking what assumptions matter: empty input, duplicates, negatives, sortedness, or exactly one solution.'
        if stage == 'approach_discussion':
            return problem.get('hints', ['Think about what information from earlier positions would help now.'])[0]
        if stage == 'coding_discussion' and code.strip():
            return 'Check your update order carefully. Make sure the state changes happen at the right moment, especially around duplicates and boundary cases.'
        if stage == 'coding_discussion':
            return 'Write the skeleton first: initialize state, iterate, update the state, and return the answer.'
        return 'State the final time and space complexity and compare it to one alternative solution.'

    def _mock_feedback(self, session: dict[str, Any], transcript: list[dict[str, Any]], code: str = '') -> dict[str, Any]:
        problem = session.get('problem') or DEFAULT_PROBLEM
        user_messages = [m.get('content', '') for m in transcript if m.get('role') == 'user']
        joined = ' '.join(user_messages).lower()
        asks_clarification = any(any(k in m.lower() for k in ['constraint', 'clarify', 'duplicate', 'negative', 'edge', '?']) for m in user_messages)
        mentions_approach = any(k in joined for k in ['hash', 'map', 'prefix', 'dfs', 'bfs', 'dp', 'dynamic', 'sort', 'two pointer', 'window', 'queue', 'stack'])
        mentions_complexity = any(k in joined for k in ['time complexity', 'space complexity', 'big o', 'complexity'])
        has_code = bool(code.strip())
        long_code = len(code.strip()) > 40

        communication = 58 + (8 if len(user_messages) >= 2 else 0) + (8 if asks_clarification else 0) + (6 if not contains_any(joined, LOW_CONFIDENCE) else 0)
        problem_solving = 55 + (12 if mentions_approach else 0) + (6 if asks_clarification else 0) + (5 if 'correct' in joined or 'because' in joined else 0)
        technical = 48 + (18 if has_code else 0) + (8 if long_code else 0) + (8 if mentions_complexity else 0)
        overall = round((communication + problem_solving + technical) / 3)
        overall = max(35, min(96, overall))
        communication = max(35, min(98, communication))
        problem_solving = max(35, min(98, problem_solving))
        technical = max(25, min(98, technical))

        strengths = []
        if asks_clarification:
            strengths.append('Asked clarification questions before jumping into implementation')
        if mentions_approach:
            strengths.append('Named a plausible high-level approach and relevant data structures')
        if has_code:
            strengths.append('Used the code draft area to translate ideas into implementation details')
        if mentions_complexity:
            strengths.append('Discussed time and space complexity instead of stopping at correctness')
        if not strengths:
            strengths = ['Stayed engaged with the problem and attempted to reason through the interview']

        improvements = []
        if not asks_clarification:
            improvements.append('Ask clarifying questions earlier to reduce ambiguity')
        if not mentions_approach:
            improvements.append('State the algorithm and core data structure more explicitly before coding')
        if not has_code:
            improvements.append('Write code or pseudocode so implementation depth can be assessed')
        if not mentions_complexity:
            improvements.append('Close the solution with explicit time and space complexity')
        if contains_any(joined, LOW_CONFIDENCE):
            improvements.append('Use the hints to recover from uncertainty instead of stopping after short replies')
        if not improvements:
            improvements = ['Tighten edge-case coverage and correctness explanations']

        edge_cases = []
        if not any(k in joined for k in ['empty', 'single', 'duplicate', 'negative', 'null']):
            edge_cases.extend(['Empty input handling', 'Single element or duplicate-heavy input'])
        if problem and problem['topic'] in {'Trees', 'Graphs'}:
            edge_cases.append('Null root or disconnected structure assumptions')
        if problem and problem['topic'] == 'Dynamic Programming':
            edge_cases.append('Base cases and off-by-one transitions')
        if not edge_cases:
            edge_cases = ['Boundary conditions and unusual input shapes']

        related = {
            'Arrays': ['Hash Tables', 'Two Pointers', 'Sliding Window'],
            'Strings': ['Sliding Window', 'Hash Tables', 'Two Pointers'],
            'Trees': ['Binary Trees', 'DFS/BFS', 'Recursion'],
            'Graphs': ['DFS/BFS', 'Union Find', 'Shortest Paths'],
            'Dynamic Programming': ['Knapsack', 'String DP', 'Memoization'],
        }
        suggested = related.get(session['topic'], ['Hash Tables', 'Two Pointers', 'Recursion'])

        duration_used = session.get('durationUsed') or session.get('duration')
        return {
            'sessionId': session['id'],
            'overallScore': overall,
            'communicationScore': communication,
            'problemSolvingScore': problem_solving,
            'technicalScore': technical,
            'topic': session['topic'],
            'difficulty': session['difficulty'],
            'duration': session.get('duration'),
            'durationUsed': duration_used,
            'date': _session_date(session),
            'strengths': strengths,
            'improvements': improvements,
            'missedEdgeCases': edge_cases,
            'suggestedTopics': suggested,
            'communicationFeedback': 'Your communication is strongest when you state assumptions, explain your approach in steps, and narrate changes in your code draft as you work.',
            'problemSolvingFeedback': 'Aim for a consistent arc: clarify constraints, choose the data structure, justify correctness, draft code, and close with complexity and edge cases.',
        }
