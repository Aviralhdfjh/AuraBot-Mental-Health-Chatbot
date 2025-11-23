const express = require('express');
const cors = require('cors');
const axios = require('axios');
const bcrypt = require('bcrypt');
const jwt = require('jsonwebtoken');
const storage = require('./db/fileStorage');

const app = express();
const PORT = 3001;
const JWT_SECRET = process.env.JWT_SECRET || 'your-jwt-secret-change-in-production';

app.use(cors({ origin: 'http://localhost:5173', credentials: true }));
app.use(express.json());

// helper to wrap async route handlers
const wrap = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);

// auth middleware
const auth = (req, res, next) => {
  const token = req.headers.authorization?.split(' ')[1];
  if (!token) return res.status(401).json({ error: 'No token' });
  try {
    req.user = jwt.verify(token, JWT_SECRET);
    next();
  } catch {
    res.status(403).json({ error: 'Invalid token' });
  }
};

// Register
app.post('/api/auth/register', wrap(async (req, res) => {
  const { name, email, password } = req.body;
  if (!name || !email || !password || password.length < 6) return res.status(400).json({ error: 'Invalid input' });
  if (await storage.findUser({ email })) return res.status(400).json({ error: 'Email already exists' });

  const user = await storage.createUser({ name, email, password: await bcrypt.hash(password, 12) });
  const token = jwt.sign({ userId: user._id }, JWT_SECRET, { expiresIn: '7d' });

  res.status(201).json({ success: true, token, user: { id: user._id, name: user.name, email: user.email } });
}));

// Login
app.post('/api/auth/login', wrap(async (req, res) => {
  const { email, password } = req.body;
  const user = await storage.findUser({ email });
  if (!user || !(await bcrypt.compare(password, user.password))) return res.status(401).json({ error: 'Invalid credentials' });

  const token = jwt.sign({ userId: user._id }, JWT_SECRET, { expiresIn: '7d' });
  res.json({ success: true, token, user: { id: user._id, name: user.name, email: user.email } });
}));

// Verify token
app.get('/api/auth/verify', wrap(async (req, res) => {
  const token = req.headers.authorization?.split(' ')[1];
  if (!token) return res.status(401).json({ error: 'No token' });

  const { userId } = jwt.verify(token, JWT_SECRET);
  const user = await storage.findUser({ _id: userId });
  if (!user) return res.status(401).json({ error: 'User not found' });

  res.json({ success: true, user: { id: user._id, name: user.name, email: user.email } });
}));

// Get chat history
app.get('/api/history', auth, wrap(async (req, res) => {
  const messages = await storage.findMessages({ userId: req.user.userId });
  res.json(messages);
}));

// Crisis keywords (mirror of Flask service for extra safety)
const CRISIS_KEYWORDS = [
  'kill myself',
  'suicide',
  'suicidal',
  'end my life',
  'want to die',
  'self harm',
  'hurt myself',
  'not worth living'
];

// Chat processing
app.post('/api/v1/chat/process', auth, wrap(async (req, res) => {
  const { message } = req.body;
  if (!message) return res.status(400).json({ error: 'Message required' });

  const userId = req.user.userId;

  // Local crisis detection as a safety net
  const lower = String(message).toLowerCase();
  const localCrisis = CRISIS_KEYWORDS.some((kw) => lower.includes(kw));

  // Save user message
  await storage.createMessage({ userId, text: message, sender: 'user' });

  // Call AI service (Flask) with timeout (max 8 seconds)
  const aiRes = await axios.post('http://localhost:5000/api/v1/chat/process', {
    message,
    user_id: userId
  }, {
    timeout: 8000  // 8 second timeout
  });

  const botData = aiRes.data || {};

  // Expected shape from /api/v1/chat/process:
  // { response_text, crisis_flag, safety_score, ... }
  let responseText = botData.response_text || '';
  const remoteCrisis = Boolean(botData.crisis_flag);
  const safetyScore = botData.safety_score ?? null;

  // Combine remote crisis flag with our own keyword safety net
  const crisisFlag = Boolean(localCrisis || remoteCrisis);
  if (crisisFlag && !remoteCrisis) {
    // If local says crisis but remote didn't, override with clear crisis message
    responseText =
      "I'm very concerned about what you're going through. Please reach out for immediate help:\n" +
      "• National Suicide Prevention Helpline (India): 111\n" +
      "• State Mental Health Helpline (UP): 104\n" +
      "You don't have to face this alone.";
  }

  const botMsg = await storage.createMessage({
    userId,
    text: responseText,
    sender: 'bot',
    sentiment: crisisFlag ? 'Crisis' : 'Normal',
    crisis_flag: crisisFlag,
    safety_score: safetyScore
  });

  res.json({
    response_text: responseText,
    crisis_flag: crisisFlag,
    safety_score: safetyScore,
    _id: botMsg._id
  });
}));

// Log mood
app.post('/api/v1/user/log_mood', auth, wrap(async (req, res) => {
  const { mood_level, notes } = req.body;
  if (!mood_level || mood_level < 1 || mood_level > 10) return res.status(400).json({ error: 'Mood level must be 1-10' });

  const user = await storage.findUser({ _id: req.user.userId });
  const moodEntry = { mood_level: parseInt(mood_level), timestamp: new Date().toISOString(), notes: notes || '' };
  await storage.updateUser(req.user.userId, { mood_history: [...(user.mood_history || []), moodEntry] });

  res.json({ success: true, mood_entry: moodEntry });
}));

// Get mood history
app.get('/api/v1/user/mood_history', auth, wrap(async (req, res) => {
  const limit = parseInt(req.query.limit) || 30;
  const user = await storage.findUser({ _id: req.user.userId });
  if (!user) return res.status(404).json({ error: 'User not found' });

  const moodHistory = (user.mood_history || []).slice(-limit);
  res.json({ success: true, mood_history: moodHistory, total_entries: moodHistory.length });
}));

// Clear chat history
app.post('/api/clear_history', auth, wrap(async (req, res) => {
  await storage.deleteMessages({ userId: req.user.userId });
  res.json({ message: 'History cleared' });
}));

// Save feedback
app.post('/api/feedback', auth, wrap(async (req, res) => {
  const { messageId, feedback } = req.body;
  await storage.createFeedback({ messageId, feedback });
  res.json({ message: 'Feedback saved' });
}));

// global error handler
app.use((err, req, res, next) => {
  console.error(err && (err.message || err));
  res.status(500).json({ error: typeof err === 'string' ? err : 'Server error' });
});

app.listen(PORT, () => {
  console.log(`Server running on http://localhost:${PORT} (file-based storage)`);
});
