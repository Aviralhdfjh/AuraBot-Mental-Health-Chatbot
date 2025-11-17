import React, { useState, useRef, useEffect } from 'react';
import { useAuth } from './contexts/AuthContext';
import LoginForm from './components/LoginForm';
import RegisterForm from './components/RegisterForm';
import CrisisModal from './components/CrisisModal';

function App() {
  const { user, isLoading: authLoading, login, register, logout, isAuthenticated } = useAuth();
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [showLogin, setShowLogin] = useState(true);
  const [showCrisis, setShowCrisis] = useState(false);
  const [feedback, setFeedback] = useState({});
  const [theme, setTheme] = useState(() => localStorage.getItem('theme') || 'light');
  const chatEndRef = useRef(null);

  // Fetch chat history on mount
  useEffect(() => {
    if (!isAuthenticated) return;
    
    const fetchHistory = async () => {
      try {
        const token = localStorage.getItem('token');
        const res = await fetch('http://localhost:3001/api/history', {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        const history = await res.json();
        
        if (Array.isArray(history) && history.length > 0) {
          setMessages(history);
        } else if (user?.name) {
          setMessages([{
            text: `Hello ${user.name}! How are you feeling today?`,
            sender: 'bot',
            id: Date.now()
          }]);
        }
      } catch (err) {
        console.error(err);
      }
    };
    
    fetchHistory();
  }, [isAuthenticated, user?.name]);

  // Sync theme with document root & localStorage
  useEffect(() => {
    if (theme === 'dark') {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
    localStorage.setItem('theme', theme);
  }, [theme]);

  // Auto-scroll to bottom
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const sendMessage = async () => {
    if (!input.trim()) return;

    const userMsg = { text: input, sender: 'user' };
    setMessages(prev => [...prev, userMsg]);
    const currentInput = input;
    setInput('');
    setLoading(true);

    try {
      const token = localStorage.getItem('token');
      const res = await fetch('http://localhost:3001/api/v1/chat/process', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          message: currentInput,
          user_id: user?.id || 'anonymous'
        })
      });

      const data = await res.json();
      
      if (data.crisis_flag) {
        setShowCrisis(true);
      }

      const botMsg = {
        text: data.response_text,
        sender: 'bot',
        id: data._id,
        crisis: data.crisis_flag
      };
      
      setMessages(prev => [...prev, botMsg]);
    } catch (err) {
      console.error(err);
      setMessages(prev => [...prev, {
        text: 'Sorry, something went wrong. Please try again.',
        sender: 'bot'
      }]);
    } finally {
      setLoading(false);
    }
  };

  const toggleTheme = () => {
    setTheme(prev => (prev === 'light' ? 'dark' : 'light'));
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const handleFeedback = async (msgId, type) => {
    setFeedback(prev => ({ ...prev, [msgId]: type }));
    
    try {
      const token = localStorage.getItem('token');
      await fetch('http://localhost:3001/api/feedback', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({ messageId: msgId, feedback: type })
      });
    } catch (err) {
      console.error(err);
    }
  };

  const clearChat = async () => {
    try {
      const token = localStorage.getItem('token');
      await fetch('http://localhost:3001/api/clear_history', {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${token}` }
      });
      setMessages([]);
      setFeedback({});
    } catch (err) {
      console.error(err);
    }
  };

  // Show loading screen
  if (authLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500"></div>
      </div>
    );
  }

  // Show auth forms
  if (!isAuthenticated) {
    return showLogin ? (
      <LoginForm 
        onLogin={login}
        onSwitchToRegister={() => setShowLogin(false)}
        theme={theme}
        onToggleTheme={toggleTheme}
      />
    ) : (
      <RegisterForm 
        onRegister={register}
        onSwitchToLogin={() => setShowLogin(true)}
        theme={theme}
        onToggleTheme={toggleTheme}
      />
    );
  }

  // Main chat interface
  return (
    <div className="flex flex-col h-screen bg-background dark:bg-background-dark text-gray-800 dark:text-gray-200">
      {/* Header */}
      <header className="bg-primary dark:bg-header-dark text-white p-4 flex justify-between items-center shadow">
        <div>
          <h1 className="text-xl font-bold">Support Chat</h1>
          <span className="text-sm opacity-90">Welcome, {user?.name}!</span>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={toggleTheme}
            className="p-2 rounded-full hover:bg-white/20 transition-colors"
            aria-label="Toggle dark mode"
          >
            <img
              src={theme === 'light' ? '/moon.svg' : '/sun.svg'}
              alt={theme === 'light' ? 'Enable dark mode' : 'Disable dark mode'}
              className="w-5 h-5"
            />
          </button>
          <button onClick={clearChat} className="px-3 py-1 bg-white/20 rounded hover:bg-white/30">
            Clear
          </button>
          <button onClick={logout} className="px-3 py-1 bg-white/20 rounded hover:bg-white/30">
            Logout
          </button>
        </div>
      </header>

      {/* Messages */}
      <main className="flex-1 overflow-y-auto p-4">
        <div className="max-w-3xl mx-auto space-y-4">
          {messages.map((msg, i) => (
            <div key={i} className={`flex ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className="flex flex-col gap-2">
                <div
                  className={`rounded-2xl px-4 py-3 max-w-lg shadow ${
                    msg.crisis
                      ? 'bg-red-500 text-white'
                      : msg.sender === 'user'
                      ? 'bg-user-bubble text-white'
                      : 'bg-bot-bubble text-gray-800 dark:bg-bot-bubble-dark dark:text-gray-200'
                  }`}
                >
                  {msg.text}
                </div>
                
                {/* Feedback buttons */}
                {msg.sender === 'bot' && !msg.crisis && !feedback[msg.id] && (
                  <div className="flex gap-2">
                    <button
                      onClick={() => handleFeedback(msg.id, 'good')}
                      className="text-sm px-2 py-1 rounded hover:bg-gray-100"
                    >
                      👍
                    </button>
                    <button
                      onClick={() => handleFeedback(msg.id, 'bad')}
                      className="text-sm px-2 py-1 rounded hover:bg-gray-100"
                    >
                      👎
                    </button>
                  </div>
                )}
                {feedback[msg.id] && (
                  <span className="text-xs text-gray-500">✓ Feedback sent</span>
                )}
              </div>
            </div>
          ))}
          
        {/* Loading indicator */}
        {loading && (
          <div className="flex justify-start">
            <div className="rounded-2xl px-4 py-3 shadow bg-bot-bubble text-gray-800 dark:bg-bot-bubble-dark dark:text-gray-200">
                <div className="flex gap-1">
                  <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce"></div>
                  <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{animationDelay: '0.2s'}}></div>
                  <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{animationDelay: '0.4s'}}></div>
                </div>
              </div>
            </div>
          )}
          
          <div ref={chatEndRef} />
        </div>
      </main>

      {/* Input */}
      <footer className="p-4 bg-white dark:bg-footer-dark border-t dark:border-gray-700 shadow">
        <div className="max-w-3xl mx-auto flex gap-3">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={handleKeyPress}
            className="flex-1 p-3 border rounded-xl focus:outline-none focus:ring-2 focus:ring-primary dark:bg-input-dark dark:text-white dark:border-gray-600"
            placeholder="Share your thoughts..."
            disabled={loading}
          />
          <button
            onClick={sendMessage}
            className="bg-primary text-white px-6 py-3 rounded-xl hover:bg-primary-hover disabled:bg-teal-300 disabled:cursor-not-allowed"
            disabled={loading || !input.trim()}
          >
            {loading ? 'Sending...' : 'Send'}
          </button>
        </div>
      </footer>

      {/* Crisis Modal */}
      <CrisisModal
        isOpen={showCrisis}
        userContact={user?.crisis_contact}
        onClose={() => setShowCrisis(false)}
      />
    </div>
  );
}

export default App;